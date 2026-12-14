"""Phân tích lỗi lan truyền giữa các node và chấm điểm bằng LLM giám khảo."""

from datetime import date

from regchange.evaluation.error_propagation import dong_gop_node5, lan_truyen_tu_node1
from regchange.evaluation.judge import LLMJudge
from regchange.llm.client import LLMResponse
from regchange.schemas import Citation, ImpactLevel, ImpactRecord, VerificationStatus

DOC = "50/2024/TT-NHNN"


def _r(
    change_id: str,
    process_id: str,
    status: VerificationStatus = VerificationStatus.VERIFIED,
) -> ImpactRecord:
    return ImpactRecord(
        impact_id=f"{change_id}__{process_id}",
        change_id=change_id,
        process_id=process_id,
        affected_section="Bước 4",
        impact_level=ImpactLevel.MUST_CHANGE,
        gap_description="Không còn phù hợp.",
        recommended_action="Sửa bước 4.",
        responsible_department=["Công nghệ thông tin"],
        deadline=date(2026, 3, 1),
        citations=[
            Citation(document=DOC, article="Điều 8", clause="Khoản 5", quote="không cho phép")
        ],
        verification_status=status,
        confidence=0.9,
    )


# --- Lỗi lan truyền từ Node 1 ---------------------------------------------


def test_node1_bo_sot_mot_thay_doi_lam_mat_cac_dong_phia_sau():
    """Chạy trên nhãn gold cho 3 dòng; chạy qua Node 1 chỉ còn 2 — một thay đổi bị bỏ sót."""
    tren_gold = [_r("C1", "QT-01"), _r("C1", "QT-02"), _r("C2", "QT-03")]
    tren_node1 = [_r("C1", "QT-01"), _r("C1", "QT-02")]

    kq = lan_truyen_tu_node1(tren_gold, tren_node1)

    assert kq.so_dong_mat == 1
    assert kq.ty_le_mat == 1 / 3
    assert kq.thay_doi_mat_hoan_toan == ["C2"]


def test_node1_bat_nham_sinh_ra_dong_thua():
    kq = lan_truyen_tu_node1([_r("C1", "QT-01")], [_r("C1", "QT-01"), _r("C9", "QT-05")])
    assert kq.so_dong_thua == 1
    assert kq.thay_doi_mat_hoan_toan == []


def test_khong_mat_gi_thi_ty_le_bang_0():
    dong = [_r("C1", "QT-01")]
    kq = lan_truyen_tu_node1(dong, list(dong))
    assert kq.so_dong_mat == 0 and kq.ty_le_mat == 0.0


def test_chay_gold_rong_khong_chia_cho_0():
    assert lan_truyen_tu_node1([], [_r("C1", "QT-01")]).ty_le_mat == 0.0


# --- Đóng góp của Node 5 ---------------------------------------------------


def test_node5_chan_duoc_bao_nhieu_dong_sai():
    """M1 để mọi dòng đi qua; M2 chặn dòng trích dẫn không khớp."""
    m1 = [
        _r("C1", "QT-01", VerificationStatus.PENDING),
        _r("C1", "QT-02", VerificationStatus.PENDING),
    ]
    m2 = [
        _r("C1", "QT-01", VerificationStatus.VERIFIED),
        _r("C1", "QT-02", VerificationStatus.UNVERIFIED),
    ]

    kq = dong_gop_node5(m1, m2)

    assert kq.so_dong_bi_chan == 1
    assert kq.ty_le_bi_chan == 0.5
    assert kq.dong_bi_chan == ["C1__QT-02"]


def test_node5_khong_chan_gi_thi_bao_0():
    m2 = [_r("C1", "QT-01", VerificationStatus.VERIFIED)]
    assert dong_gop_node5([_r("C1", "QT-01", VerificationStatus.PENDING)], m2).so_dong_bi_chan == 0


# --- LLM giám khảo ---------------------------------------------------------


class FakeJudge:
    def __init__(self, tra_loi: str) -> None:
        self.tra_loi = tra_loi
        self.da_nhan: list[str] = []

    def complete(self, prompt: str, **kwargs) -> LLMResponse:
        self.da_nhan.append(prompt)
        return LLMResponse(text=self.tra_loi, input_tokens=5, output_tokens=2)


def test_giam_khao_xac_nhan_ket_luan_co_can_cu():
    judge = LLMJudge(FakeJudge('{"faithful": true, "ly_do": "khớp nội dung"}'))
    diem = judge.cham(_r("C1", "QT-01"), "Không cho phép chức năng ghi nhớ mã khóa bí mật.")
    assert diem.faithful is True


def test_giam_khao_bac_ket_luan_khong_co_can_cu():
    judge = LLMJudge(FakeJudge('{"faithful": false, "ly_do": "điều khoản không nói điều này"}'))
    assert judge.cham(_r("C1", "QT-01"), "Nội dung khác hẳn.").faithful is False


def test_giam_khao_tra_rac_thi_tra_none_chu_khong_doan():
    judge = LLMJudge(FakeJudge("tôi không chắc"))
    assert judge.cham(_r("C1", "QT-01"), "nội dung") is None
