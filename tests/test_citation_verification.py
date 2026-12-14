"""Node 5 — kiểm chứng trích dẫn bằng cách so khớp với văn bản đã hợp nhất.

Node này là điều kiện bắt buộc của cấu hình M2: dòng không đạt `verified` không được vào phiếu
tác động chính thức mà phải chuyển sang hàng xử lý thủ công.
"""

from datetime import date

from regchange.nodes.n5_citation_verification import chuan_hoa_dau, verify_citations
from regchange.schemas import (
    Citation,
    ImpactLevel,
    ImpactRecord,
    LegalUnitVersion,
    UnitLevel,
    VerificationStatus,
)
from regchange.storage.versioning import VersionStore

DOC = "50/2024/TT-NHNN"
NOI_DUNG = "Không cho phép chức năng ghi nhớ mã khóa bí mật truy cập."


def _store() -> VersionStore:
    return VersionStore(
        [
            LegalUnitVersion(
                unit_path=f"{DOC}/D8/K5",
                document=DOC,
                level=UnitLevel.CLAUSE,
                article="Điều 8",
                clause="Khoản 5",
                text=NOI_DUNG,
                version=1,
                effective_from=date(2025, 1, 1),
                introduced_by=DOC,
            )
        ]
    )


def _record(quote: str, article: str = "Điều 8", clause: str | None = "Khoản 5") -> ImpactRecord:
    return ImpactRecord(
        impact_id="I1",
        change_id="C1",
        process_id="QT-IT-03",
        affected_section="Bước 4",
        impact_level=ImpactLevel.MUST_CHANGE,
        gap_description="Quy trình còn cho phép ghi nhớ mật khẩu.",
        recommended_action="Bỏ chức năng ghi nhớ mật khẩu.",
        responsible_department=["Công nghệ thông tin"],
        deadline=date(2026, 3, 1),
        citations=[Citation(document=DOC, article=article, clause=clause, quote=quote)],
        confidence=0.9,
    )


def test_trich_dan_dung_nguyen_van_duoc_xac_nhan():
    ket_qua = verify_citations(
        _record("ghi nhớ mã khóa bí mật truy cập"), _store(), date(2026, 1, 1)
    )
    assert ket_qua.verification_status is VerificationStatus.VERIFIED


def test_trich_dan_bia_bi_tu_choi():
    """Đây là loại lỗi Node 5 sinh ra để chặn: nội dung nghe hợp lý nhưng không có trong văn bản."""
    ket_qua = verify_citations(
        _record("phải mã hóa mật khẩu bằng thuật toán AES-256"), _store(), date(2026, 1, 1)
    )
    assert ket_qua.verification_status is VerificationStatus.UNVERIFIED
    assert not ket_qua.is_ready_for_review


def test_sai_mot_chu_cung_bi_tu_choi():
    ket_qua = verify_citations(
        _record("ghi nhớ mã khóa công khai truy cập"), _store(), date(2026, 1, 1)
    )
    assert ket_qua.verification_status is VerificationStatus.UNVERIFIED


def test_khac_kieu_bo_dau_thanh_van_duoc_xac_nhan():
    """ "hoà" và "hòa" là cùng một từ; NFC không gộp được nên Node 5 phải tự chuẩn hóa."""
    store = VersionStore(
        [
            LegalUnitVersion(
                unit_path=f"{DOC}/D8/K5",
                document=DOC,
                level=UnitLevel.CLAUSE,
                article="Điều 8",
                clause="Khoản 5",
                text="Đơn vị phải bảo đảm tính hoà hợp của hệ thống.",
                version=1,
                effective_from=date(2025, 1, 1),
                introduced_by=DOC,
            )
        ]
    )
    ket_qua = verify_citations(_record("tính hòa hợp của hệ thống"), store, date(2026, 1, 1))
    assert ket_qua.verification_status is VerificationStatus.VERIFIED


def test_trich_dan_tro_toi_don_vi_khong_ton_tai_thi_can_nguoi_xu_ly():
    """Không kiểm được khác với kiểm xong thấy sai — phải tách hai trạng thái."""
    ket_qua = verify_citations(_record("bất kỳ", article="Điều 99"), _store(), date(2026, 1, 1))
    assert ket_qua.verification_status is VerificationStatus.NEEDS_MANUAL


def test_khac_biet_khoang_trang_va_xuong_dong_khong_lam_truot():
    ket_qua = verify_citations(_record("ghi nhớ   mã khóa\nbí mật"), _store(), date(2026, 1, 1))
    assert ket_qua.verification_status is VerificationStatus.VERIFIED


def test_chuan_hoa_dau_gop_hai_kieu_viet():
    assert chuan_hoa_dau("hoà") == chuan_hoa_dau("hòa")
    assert chuan_hoa_dau("thuỷ") == chuan_hoa_dau("thủy")


def test_chuan_hoa_dau_khong_lam_mat_phan_biet_thanh_dieu():
    """Chuẩn hóa vị trí dấu, không được xóa dấu — "mà" và "má" vẫn phải khác nhau."""
    assert chuan_hoa_dau("mà") != chuan_hoa_dau("má")
    assert chuan_hoa_dau("ma") != chuan_hoa_dau("mà")
