"""Trang phiếu tác động — bản demo tối giản để chụp ảnh cho báo cáo."""

from datetime import date

from regchange.app.render import render_phieu
from regchange.schemas import Citation, ImpactLevel, ImpactRecord, VerificationStatus

DOC = "50/2024/TT-NHNN"


def _record(
    process_id: str = "QT-IT-01",
    status: VerificationStatus = VerificationStatus.VERIFIED,
    gap: str = "Bước 4 còn cho phép ghi nhớ mật khẩu.",
    bo_phan: str = "Công nghệ thông tin",
) -> ImpactRecord:
    return ImpactRecord(
        impact_id=f"C1__{process_id}",
        change_id="C1",
        process_id=process_id,
        affected_section="Bước 4",
        impact_level=ImpactLevel.MUST_CHANGE,
        gap_description=gap,
        recommended_action="Bỏ chức năng ghi nhớ mật khẩu.",
        responsible_department=[bo_phan],
        deadline=date(2026, 3, 1),
        citations=[
            Citation(document=DOC, article="Điều 8", clause="Khoản 5", quote="không cho phép")
        ],
        verification_status=status,
        confidence=0.9,
    )


def test_hien_thi_noi_dung_cua_tung_dong():
    html = render_phieu([_record()], tieu_de="TT 77/2025")
    assert "QT-IT-01" in html
    assert "Bước 4" in html
    assert "Bỏ chức năng ghi nhớ mật khẩu." in html
    assert "01/03/2026" in html


def test_tach_rieng_hang_cho_xu_ly_thu_cong():
    """Nguyên tắc thiết kế: dòng chưa kiểm chứng không được nằm lẫn trong phiếu chính thức."""
    html = render_phieu(
        [_record("QT-IT-01"), _record("QT-IT-09", VerificationStatus.UNVERIFIED)],
        tieu_de="TT 77/2025",
    )
    chinh_thuc = html.index("Phiếu tác động")
    thu_cong = html.index("Cần người xử lý")
    assert chinh_thuc < html.index("QT-IT-01") < thu_cong < html.index("QT-IT-09")


def test_gom_theo_bo_phan_chiu_trach_nhiem():
    html = render_phieu(
        [
            _record("QT-IT-01", bo_phan="Công nghệ thông tin"),
            _record("QT-SP-01", bo_phan="Sản phẩm"),
        ],
        tieu_de="TT 77/2025",
    )
    assert "Công nghệ thông tin" in html and "Sản phẩm" in html


def test_thoat_ky_tu_html_trong_du_lieu():
    """Nội dung quy trình do người soạn, không được để chèn thẻ vào trang."""
    html = render_phieu([_record(gap="<script>alert(1)</script>")], tieu_de="TT 77/2025")
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;" in html


def test_phieu_rong_van_dung_trang():
    html = render_phieu([], tieu_de="TT 77/2025")
    assert "<html" in html and "Không có dòng nào" in html
