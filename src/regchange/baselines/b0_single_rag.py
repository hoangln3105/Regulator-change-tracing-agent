"""Baseline B0 — RAG một lượt.

Một lần truy xuất, **một** lần gọi LLM cho toàn bộ tập quy trình ứng viên, không có bước kiểm
chứng. Đây là đối chứng chính của đề tài: nếu cấu hình đầy đủ không hơn B0 về độ chính xác trích
dẫn và khả năng truy vết, thì kiến trúc nhiều node không xứng với chi phí của nó — và đó vẫn là
một kết luận có giá trị.

Khác biệt cốt lõi so với M2, cần nêu rõ khi so sánh:

- B0 gọi LLM **một lần cho mỗi thay đổi**; M2 gọi một lần cho **mỗi cặp** điều khoản × quy trình.
- B0 không có Node 5, nên mọi dòng đều tới tay người duyệt ở trạng thái chưa kiểm chứng.
"""

import logging

from pydantic import ValidationError

from regchange.llm import prompts
from regchange.llm.parsing import doc_json
from regchange.llm.router import LLMRouter, Sensitivity
from regchange.nodes.n3_impact_retrieval import van_ban_truy_van
from regchange.retrieval.bm25 import BM25Index, van_ban_quy_trinh
from regchange.schemas import ChangeRecord, Citation, ImpactLevel, ImpactRecord

log = logging.getLogger(__name__)


def run_b0(
    change: ChangeRecord, index: BM25Index, router: LLMRouter, k: int = 5
) -> list[ImpactRecord]:
    ung_vien = index.search(van_ban_truy_van(change), k=k)
    quy_trinh = [index.get(pid) for pid in ung_vien]
    quy_trinh = [p for p in quy_trinh if p is not None]
    if not quy_trinh:
        return []

    prompt = prompts.dung(
        "b0_single_rag",
        van_ban=f"{change.target_document} (sửa đổi bởi {change.source_document})",
        vi_tri=van_ban_truy_van(change).split("\n")[0],
        dieu_khoan=change.new_text or "(điều khoản bị bãi bỏ)",
        quy_trinh="\n\n".join(
            f"### {p.process_id} — {p.title}\n{van_ban_quy_trinh(p)}" for p in quy_trinh
        ),
    )
    # Dùng **cùng mô hình lớn** như Node 4 của M1/M2. Mục 10.3 đề xuất yêu cầu các cấu hình chạy
    # trên cùng LLM: nếu B0 dùng mô hình nhỏ hơn thì chênh lệch đo được lẫn giữa đóng góp của
    # kiến trúc và đóng góp của model, và kết luận về ablation mất giá trị.
    du_lieu = doc_json(router.complete(Sensitivity.INTERNAL, prompt, large=True).text)
    if du_lieu is None:
        return []

    hop_le = {p.process_id: p for p in quy_trinh}
    ket_qua = []
    for item in du_lieu.get("impacts", []):
        process = hop_le.get(item.get("process_id"))
        if process is None:
            log.warning(
                "B0 nhắc tới quy trình không có trong tập ứng viên: %r", item.get("process_id")
            )
            continue
        try:
            ket_qua.append(
                ImpactRecord(
                    impact_id=f"{change.change_id}__{process.process_id}",
                    change_id=change.change_id,
                    process_id=process.process_id,
                    affected_section=item.get("affected_section") or "",
                    impact_level=ImpactLevel(item.get("impact_level", "review")),
                    gap_description=item.get("gap_description", ""),
                    recommended_action=item.get("recommended_action", ""),
                    responsible_department=item.get("responsible_department")
                    or process.departments,
                    deadline=min(p.effective_date for p in change.effective),
                    citations=[
                        Citation(
                            document=change.target_document,
                            article=c.get("article") or change.affected_article,
                            clause=c.get("clause"),
                            point=c.get("point"),
                            quote=c.get("quote", ""),
                        )
                        for c in item.get("citations", [])
                        if c.get("quote")
                    ],
                    confidence=float(item.get("confidence", 0.0)),
                )
            )
        except (ValidationError, ValueError, TypeError) as e:
            log.warning("B0 trả về dòng không hợp lệ: %s", e)
    return ket_qua
