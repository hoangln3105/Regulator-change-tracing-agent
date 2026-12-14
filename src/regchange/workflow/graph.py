"""Điều phối 5 node bằng LangGraph, theo mô hình map-reduce trên từng điều khoản.

Các node chỉ phụ thuộc nhau trong phạm vi **một điều khoản**; các điều khoản khác nhau độc lập
nên được rẽ nhánh song song. Nhờ đó thời gian xử lý một sự kiện tiệm cận thời gian của điều khoản
chậm nhất thay vì tổng thời gian của tất cả.

Bản thân bộ điều phối là mã nguồn xác định — không có LLM nào quyết định luồng đi.
"""

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from regchange.llm.router import LLMRouter
from regchange.nodes.n1_change_extraction import extract_changes
from regchange.nodes.n2_consolidation import consolidate
from regchange.nodes.n3_impact_retrieval import retrieve_candidates
from regchange.nodes.n4_gap_analysis import analyse_gap
from regchange.nodes.n5_citation_verification import verify_citations
from regchange.retrieval.bm25 import BM25Index
from regchange.storage.versioning import VersionStore
from regchange.workflow.state import PipelineConfig, WorkflowState


class Pipeline:
    """Đồ thị đã biên dịch kèm router — giữ router để báo cáo chi phí token sau khi chạy."""

    def __init__(self, graph, router: LLMRouter, config: PipelineConfig) -> None:
        self._graph = graph
        self.router = router
        self.config = config

    def invoke(self, state: WorkflowState) -> WorkflowState:
        return self._graph.invoke(state)


def build_pipeline(index: BM25Index, router: LLMRouter, config: PipelineConfig) -> Pipeline:
    def n1_tach_thay_doi(state: WorkflowState) -> dict:
        if state.get("changes"):
            return {}
        return {
            "changes": extract_changes(
                state["blocks"],
                source_document=state["source_document"],
                target_document=state["target_document"],
                router=router,
            )
        }

    def n2_hop_nhat(state: WorkflowState) -> dict:
        consolidated = consolidate(list(state["units"]), state["changes"])
        return {"consolidated": consolidated, "store": VersionStore(consolidated)}

    def re_nhanh(state: WorkflowState):
        """Map: mỗi điều khoản thay đổi là một nhánh độc lập."""
        if not state.get("changes"):
            return "n5_kiem_chung"
        return [Send("n3_n4_phan_tich", {"change": change}) for change in state["changes"]]

    def n3_n4_phan_tich(nhanh: dict) -> dict:
        change = nhanh["change"]
        impacts = []
        for process_id in retrieve_candidates(change, index, k=config.k, router=router):
            process = index.get(process_id)
            if process is None:
                continue
            if (record := analyse_gap(change, process, router)) is not None:
                impacts.append(record)
        return {"raw_impacts": impacts}

    def n5_kiem_chung(state: WorkflowState) -> dict:
        raw = state.get("raw_impacts", [])
        if not config.enable_verification:
            # Cấu hình M1: giữ nguyên trạng thái `pending`, dòng nào cũng tới tay người duyệt.
            return {"impacts": list(raw)}
        store = state["store"]
        return {
            "impacts": [
                verify_citations(r, store, config.on_date, config.subject, router) for r in raw
            ]
        }

    builder = StateGraph(WorkflowState)
    builder.add_node("n1_tach_thay_doi", n1_tach_thay_doi)
    builder.add_node("n2_hop_nhat", n2_hop_nhat)
    builder.add_node("n3_n4_phan_tich", n3_n4_phan_tich)
    builder.add_node("n5_kiem_chung", n5_kiem_chung)

    builder.add_edge(START, "n1_tach_thay_doi")
    builder.add_edge("n1_tach_thay_doi", "n2_hop_nhat")
    builder.add_conditional_edges("n2_hop_nhat", re_nhanh, ["n3_n4_phan_tich", "n5_kiem_chung"])
    builder.add_edge("n3_n4_phan_tich", "n5_kiem_chung")
    builder.add_edge("n5_kiem_chung", END)

    return Pipeline(builder.compile(), router, config)
