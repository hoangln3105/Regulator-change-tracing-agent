"""Workflow 5 node và baseline B0, chạy end-to-end với LLM giả.

Ba cấu hình trong thực nghiệm ablation:

- **B0** — RAG một lượt: một lần truy xuất, một lần gọi LLM, không kiểm chứng.
- **M1** — đủ 5 node nhưng **tắt** Node 5.
- **M2** — cấu hình đầy đủ.

M1 và M2 chỉ khác nhau một cờ, nên chênh lệch giữa chúng đo đúng phần đóng góp của Node 5.
"""

import json
from datetime import date

from regchange.baselines.b0_single_rag import run_b0
from regchange.llm.client import LLMResponse
from regchange.llm.router import LLMRouter, Sensitivity
from regchange.retrieval.bm25 import BM25Index
from regchange.schemas import (
    ChangeRecord,
    ChangeType,
    EffectivePeriod,
    InternalProcess,
    LegalUnitVersion,
    ProcessStep,
    UnitLevel,
    VerificationStatus,
)
from regchange.workflow.graph import build_pipeline
from regchange.workflow.state import PipelineConfig

DOC = "50/2024/TT-NHNN"
SRC = "77/2025/TT-NHNN"
CU = "Cho phép chức năng ghi nhớ mã khóa bí mật truy cập."
MOI = "Không cho phép chức năng ghi nhớ mã khóa bí mật truy cập."

QUY_TRINH = [
    InternalProcess(
        process_id="QT-IT-01",
        title="Đăng nhập Mobile Banking",
        departments=["Công nghệ thông tin"],
        purpose="Hướng dẫn đăng nhập",
        scope="Toàn hàng",
        steps=[ProcessStep(step_id="Bước 4", text="Cho phép ghi nhớ mật khẩu đăng nhập.")],
    ),
    InternalProcess(
        process_id="QT-HR-01",
        title="Tuyển dụng",
        departments=["Nhân sự"],
        purpose="Tuyển người",
        scope="Toàn hàng",
        steps=[ProcessStep(step_id="Bước 1", text="Đăng tin tuyển dụng.")],
    ),
]

UNITS = [
    LegalUnitVersion(
        unit_path=f"{DOC}/D8/K5",
        document=DOC,
        level=UnitLevel.CLAUSE,
        article="Điều 8",
        clause="Khoản 5",
        text=CU,
        version=1,
        effective_from=date(2025, 1, 1),
        introduced_by=DOC,
    )
]

CHANGE = ChangeRecord(
    change_id="TT77_2025_D8_K5",
    source_document=SRC,
    source_location="Điều 5, Khoản 3",
    target_document=DOC,
    change_type=ChangeType.MODIFY,
    affected_article="Điều 8",
    affected_clause="Khoản 5",
    new_text=MOI,
    effective=[EffectivePeriod(effective_date=date(2026, 3, 1))],
)


def _ket_qua_n4(quote: str) -> str:
    return json.dumps(
        {
            "impact_level": "must_change",
            "affected_section": "Bước 4",
            "gap_description": "Bước 4 còn cho phép ghi nhớ mật khẩu.",
            "recommended_action": "Bỏ chức năng ghi nhớ mật khẩu.",
            "responsible_department": ["Công nghệ thông tin"],
            "citations": [{"article": "Điều 8", "clause": "Khoản 5", "quote": quote}],
            "confidence": 0.9,
        },
        ensure_ascii=False,
    )


class ScriptedLLM:
    """Trả lời theo nội dung prompt: xác nhận ở Node 3, JSON ở Node 4."""

    def __init__(self, quote: str = "ghi nhớ mã khóa bí mật truy cập") -> None:
        self.quote = quote
        self.so_lan = 0

    def complete(self, prompt: str, **kwargs) -> LLMResponse:
        self.so_lan += 1
        if "CO hoặc KHONG" in prompt:
            text = "CO" if "Mobile Banking" in prompt else "KHONG"
        else:
            text = _ket_qua_n4(self.quote)
        return LLMResponse(text=text, input_tokens=10, output_tokens=5)


def _router(llm) -> LLMRouter:
    return LLMRouter({Sensitivity.PUBLIC: llm, Sensitivity.INTERNAL: llm})


def _chay(config: PipelineConfig, llm) -> dict:
    pipeline = build_pipeline(BM25Index(QUY_TRINH), _router(llm), config)
    return pipeline.invoke(
        {
            "units": list(UNITS),
            "changes": [CHANGE],
            "source_document": SRC,
            "target_document": DOC,
        }
    )


def test_m2_sinh_phieu_tac_dong_da_kiem_chung():
    ket_qua = _chay(PipelineConfig(on_date=date(2026, 6, 1)), ScriptedLLM())
    impacts = ket_qua["impacts"]
    assert len(impacts) == 1
    assert impacts[0].process_id == "QT-IT-01"
    assert impacts[0].verification_status is VerificationStatus.VERIFIED
    assert impacts[0].is_ready_for_review


def test_m2_chan_duoc_trich_dan_bia():
    """Giả thuyết trung tâm của đề tài: Node 5 chặn kết luận không có căn cứ."""
    llm = ScriptedLLM(quote="phải dùng thuật toán AES-256 cho mật khẩu")
    impacts = _chay(PipelineConfig(on_date=date(2026, 6, 1)), llm)["impacts"]
    assert impacts[0].verification_status is VerificationStatus.UNVERIFIED
    assert not impacts[0].is_ready_for_review


def test_m1_khong_kiem_chung_nen_trich_dan_bia_loi_qua():
    """Cùng đầu vào, cấu hình M1 để dòng bịa đi thẳng tới người duyệt."""
    llm = ScriptedLLM(quote="phải dùng thuật toán AES-256 cho mật khẩu")
    config = PipelineConfig(on_date=date(2026, 6, 1), enable_verification=False)
    impacts = _chay(config, llm)["impacts"]
    assert impacts[0].verification_status is VerificationStatus.PENDING


def test_node_2_hop_nhat_truoc_khi_phan_tich():
    """Node 4 phải nhìn thấy nội dung **sau** sửa đổi, không phải nội dung cũ."""
    ket_qua = _chay(PipelineConfig(on_date=date(2026, 6, 1)), ScriptedLLM())
    store = ket_qua["store"]
    assert store.unit_at(f"{DOC}/D8/K5", date(2026, 6, 1)).text == MOI
    assert store.unit_at(f"{DOC}/D8/K5", date(2025, 6, 1)).text == CU


def test_quy_trinh_khong_lien_quan_bi_loai_o_node_3():
    ket_qua = _chay(PipelineConfig(on_date=date(2026, 6, 1)), ScriptedLLM())
    assert "QT-HR-01" not in [i.process_id for i in ket_qua["impacts"]]


def test_ghi_nhan_chi_phi_token():
    llm = ScriptedLLM()
    pipeline = build_pipeline(
        BM25Index(QUY_TRINH), _router(llm), PipelineConfig(on_date=date(2026, 6, 1))
    )
    router = pipeline.router
    pipeline.invoke(
        {"units": list(UNITS), "changes": [CHANGE], "source_document": SRC, "target_document": DOC}
    )
    assert router.usage.calls > 0
    assert router.usage.input_tokens > 0


# --- B0 -------------------------------------------------------------------


def test_b0_mot_luot_sinh_duoc_phieu_tac_dong():
    ket_qua_b0 = json.dumps(
        {
            "impacts": [
                {
                    "process_id": "QT-IT-01",
                    "impact_level": "must_change",
                    "affected_section": "Bước 4",
                    "gap_description": "Còn cho phép ghi nhớ mật khẩu.",
                    "recommended_action": "Bỏ chức năng.",
                    "responsible_department": ["Công nghệ thông tin"],
                    "citations": [
                        {"article": "Điều 8", "clause": "Khoản 5", "quote": "ghi nhớ mã khóa"}
                    ],
                    "confidence": 0.8,
                }
            ]
        },
        ensure_ascii=False,
    )

    class B0LLM:
        def complete(self, prompt, **kwargs):
            return LLMResponse(text=ket_qua_b0, input_tokens=50, output_tokens=20)

    impacts = run_b0(CHANGE, BM25Index(QUY_TRINH), _router(B0LLM()), k=2)
    assert len(impacts) == 1
    assert impacts[0].process_id == "QT-IT-01"
    assert impacts[0].verification_status is VerificationStatus.PENDING


def test_b0_goi_llm_dung_mot_lan_cho_moi_thay_doi():
    """Khác biệt cốt lõi với M2: B0 không gọi theo từng cặp."""

    class DemLLM:
        def __init__(self):
            self.so_lan = 0

        def complete(self, prompt, **kwargs):
            self.so_lan += 1
            return LLMResponse(text='{"impacts": []}', input_tokens=1, output_tokens=1)

    llm = DemLLM()
    run_b0(CHANGE, BM25Index(QUY_TRINH), _router(llm), k=2)
    assert llm.so_lan == 1
