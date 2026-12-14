"""Node 3 (truy xuất quy trình bị ảnh hưởng) và Node 4 (phân tích khoảng trống)."""

import json
from datetime import date

import pytest

from regchange.llm.client import LLMResponse
from regchange.llm.router import LLMRouter, Sensitivity
from regchange.nodes.n3_impact_retrieval import retrieve_candidates
from regchange.nodes.n4_gap_analysis import analyse_gap
from regchange.retrieval.bm25 import BM25Index
from regchange.schemas import (
    ChangeRecord,
    ChangeType,
    EffectivePeriod,
    ImpactLevel,
    InternalProcess,
    ProcessStep,
)

DOC = "50/2024/TT-NHNN"


class FakeLLM:
    def __init__(self, tra_loi: list[str] | str) -> None:
        self.tra_loi = [tra_loi] if isinstance(tra_loi, str) else list(tra_loi)
        self.da_nhan: list[str] = []

    def complete(self, prompt: str, **kwargs) -> LLMResponse:
        self.da_nhan.append(prompt)
        text = self.tra_loi[min(len(self.da_nhan) - 1, len(self.tra_loi) - 1)]
        return LLMResponse(text=text, input_tokens=10, output_tokens=5)


def _qt(pid: str, title: str, buoc: str) -> InternalProcess:
    return InternalProcess(
        process_id=pid,
        title=title,
        departments=["Công nghệ thông tin"],
        purpose=f"Mục đích {title}",
        scope="Toàn hàng",
        steps=[ProcessStep(step_id="Bước 4", text=buoc)],
    )


QUY_TRINH = [
    _qt("QT-IT-01", "Đăng nhập Mobile Banking", "Cho phép ghi nhớ mật khẩu đăng nhập."),
    _qt("QT-OP-01", "Mở thẻ tín dụng", "Thẩm định hồ sơ khách hàng."),
    _qt("QT-HR-01", "Tuyển dụng", "Đăng tin tuyển dụng."),
]

CHANGE = ChangeRecord(
    change_id="TT77_2025_D8_K5",
    source_document="77/2025/TT-NHNN",
    source_location="Điều 5, Khoản 3",
    target_document=DOC,
    change_type=ChangeType.MODIFY,
    affected_article="Điều 8",
    affected_clause="Khoản 5",
    new_text="5. Không cho phép chức năng ghi nhớ mã khóa bí mật truy cập.",
    effective=[
        EffectivePeriod(effective_date=date(2026, 3, 1)),
        EffectivePeriod(effective_date=date(2026, 10, 1), applicable_subject="don_vi_chi_to_chuc"),
    ],
)


# --- Node 3 ---------------------------------------------------------------


def test_khong_co_llm_thi_tra_ve_top_k_cua_bm25():
    index = BM25Index(QUY_TRINH)
    ket_qua = retrieve_candidates(CHANGE, index, k=2, router=LLMRouter({}))
    assert len(ket_qua) == 2
    assert ket_qua[0] == "QT-IT-01"


def test_llm_loc_bot_ung_vien_khong_lien_quan():
    index = BM25Index(QUY_TRINH)
    noi_bo = FakeLLM(["CO", "KHONG", "KHONG"])
    router = LLMRouter({Sensitivity.INTERNAL: noi_bo})
    assert retrieve_candidates(CHANGE, index, k=3, router=router) == ["QT-IT-01"]


def test_noi_dung_quy_trinh_di_qua_nhanh_noi_bo_khong_qua_nhanh_cong_khai():
    """Tính chất an toàn: prompt của Node 3 chứa quy trình nội bộ nên không được ra client công khai."""
    cong_khai, noi_bo = FakeLLM("CO"), FakeLLM("CO")
    router = LLMRouter({Sensitivity.PUBLIC: cong_khai, Sensitivity.INTERNAL: noi_bo})

    retrieve_candidates(CHANGE, BM25Index(QUY_TRINH), k=1, router=router)

    assert noi_bo.da_nhan and "ghi nhớ mật khẩu đăng nhập" in noi_bo.da_nhan[0]
    assert cong_khai.da_nhan == []


# --- Node 4 ---------------------------------------------------------------

KET_QUA_LLM = {
    "impact_level": "must_change",
    "affected_section": "Bước 4",
    "gap_description": "Bước 4 cho phép ghi nhớ mật khẩu, trái khoản 5 Điều 8 mới.",
    "recommended_action": "Bỏ chức năng ghi nhớ mật khẩu khỏi màn hình đăng nhập.",
    "responsible_department": ["Công nghệ thông tin"],
    "citations": [
        {
            "article": "Điều 8",
            "clause": "Khoản 5",
            "quote": "Không cho phép chức năng ghi nhớ mã khóa bí mật truy cập",
        }
    ],
    "confidence": 0.86,
}


def test_dung_ban_ghi_tac_dong_tu_ket_qua_llm():
    router = LLMRouter({Sensitivity.INTERNAL: FakeLLM(json.dumps(KET_QUA_LLM, ensure_ascii=False))})
    record = analyse_gap(CHANGE, QUY_TRINH[0], router)

    assert record is not None
    assert record.change_id == CHANGE.change_id
    assert record.process_id == "QT-IT-01"
    assert record.impact_level is ImpactLevel.MUST_CHANGE
    assert record.citations[0].document == DOC
    assert record.confidence == pytest.approx(0.86)


def test_deadline_lay_moc_hieu_luc_som_nhat():
    """Bộ phận nghiệp vụ phải kịp mốc sớm nhất, không phải mốc muộn nhất."""
    router = LLMRouter({Sensitivity.INTERNAL: FakeLLM(json.dumps(KET_QUA_LLM, ensure_ascii=False))})
    assert analyse_gap(CHANGE, QUY_TRINH[0], router).deadline == date(2026, 3, 1)


def test_boc_rao_markdown_quanh_json():
    bi_rao = "```json\n" + json.dumps(KET_QUA_LLM, ensure_ascii=False) + "\n```"
    router = LLMRouter({Sensitivity.INTERNAL: FakeLLM(bi_rao)})
    assert analyse_gap(CHANGE, QUY_TRINH[0], router) is not None


def test_khong_anh_huong_thi_khong_kem_de_xuat_hanh_dong():
    ket_qua = KET_QUA_LLM | {"impact_level": "none", "recommended_action": "Không cần làm gì"}
    router = LLMRouter({Sensitivity.INTERNAL: FakeLLM(json.dumps(ket_qua, ensure_ascii=False))})
    record = analyse_gap(CHANGE, QUY_TRINH[0], router)
    assert record.impact_level is ImpactLevel.NONE
    assert record.recommended_action == ""


def test_llm_tra_ve_rac_thi_bo_qua_cap_do_chu_khong_lam_do_pipeline():
    router = LLMRouter({Sensitivity.INTERNAL: FakeLLM("xin lỗi, tôi không chắc")})
    assert analyse_gap(CHANGE, QUY_TRINH[0], router) is None


def test_trang_thai_kiem_chung_khoi_dau_la_pending():
    """Node 4 không được tự nhận là đã kiểm chứng — đó là việc của Node 5."""
    router = LLMRouter({Sensitivity.INTERNAL: FakeLLM(json.dumps(KET_QUA_LLM, ensure_ascii=False))})
    record = analyse_gap(CHANGE, QUY_TRINH[0], router)
    assert not record.is_ready_for_review
