"""Test parser trên chính TT 50/2024 — văn bản gốc của case study, không dùng dữ liệu giả."""

from datetime import date
from pathlib import Path

import pytest

from regchange.ingestion.loader import load_docx
from regchange.ingestion.parser import parse_document
from regchange.schemas import UnitLevel

DOCX = Path("data/raw/legal/50_2024_TT-NHNN.docx")
DOC = "50/2024/TT-NHNN"


@pytest.fixture(scope="module")
def units():
    return parse_document(
        load_docx(DOCX),
        document=DOC,
        introduced_by=DOC,
        default_effective=date(2025, 1, 1),
    )


def _by_path(units, path):
    found = [u for u in units if u.unit_path == path]
    assert len(found) == 1, f"mong đợi đúng 1 đơn vị {path}, có {len(found)}"
    return found[0]


def test_tach_dung_24_dieu(units):
    articles = [u for u in units if u.level is UnitLevel.ARTICLE]
    assert len(articles) == 24


def test_dieu_8_co_6_khoan(units):
    clauses = [u for u in units if u.level is UnitLevel.CLAUSE and u.article == "Điều 8"]
    assert len(clauses) == 6


def test_dieu_8_khoan_5_la_khoan_bi_tt77_sua(units):
    """Khoản 5 Điều 8 là điều khoản cấm ghi nhớ mã khóa — đích của TT 77, phải tách đúng."""
    unit = _by_path(units, f"{DOC}/D8/K5")
    assert unit.text == "Không cho phép chức năng ghi nhớ mã khóa bí mật truy cập."
    assert unit.clause == "Khoản 5"
    assert unit.level is UnitLevel.CLAUSE


def test_diem_gom_ca_tiet_vao_text(units):
    """UnitLevel không có cấp tiết, nên (i)-(iv) phải nằm trong text của điểm b."""
    unit = _by_path(units, f"{DOC}/D20/K1/Pb")
    assert unit.level is UnitLevel.POINT
    assert unit.point == "Điểm b"
    assert "(iv)" in unit.text


def test_doan_dan_khong_danh_so_thuoc_ve_dieu(units):
    """Điều 8 có câu dẫn trước khoản 1; nó thuộc text của Điều, không phải một khoản riêng."""
    article = _by_path(units, f"{DOC}/D8")
    assert article.text.startswith("Phần mềm ứng dụng Mobile Banking")  # tiêu đề Điều
    assert "do đơn vị cung cấp phải bảo đảm tuân thủ" in article.text  # đoạn dẫn
    assert not [
        u
        for u in units
        if u.level is UnitLevel.CLAUSE
        and u.article == "Điều 8"
        and "do đơn vị cung cấp phải bảo đảm tuân thủ" in (u.text or "")
    ]


def test_khoan_danh_so_tu_dong_duoc_phuc_hoi(units):
    """Điều 2 có 10 khoản, toàn bộ do Word tự đánh số.

    Ground truth: TT 77/2025 "Bổ sung khoản 11 Điều 2" — khoản mới nối tiếp cuối, nên bản gốc
    phải có đúng 10 khoản.
    """
    clauses = [u for u in units if u.level is UnitLevel.CLAUSE and u.article == "Điều 2"]
    assert [u.clause for u in clauses] == [f"Khoản {i}" for i in range(1, 11)]


def test_so_khoan_dieu_11_khop_trich_dan_cua_tt77(units):
    """TT 77 tự làm trọng tài cho việc phục hồi số khoản của Điều 11.

    Trong Điều 11, Word đặt danh sách khoản (numId 14) và danh sách điểm của khoản 3 — SMS OTP,
    Voice OTP, Email OTP, Thẻ ma trận OTP, Token OTP (numId 15) — ở **cùng ilvl 0**. Nếu đếm
    điểm thành khoản thì số khoản bị đẩy lên và không còn khớp các trích dẫn của TT 77:
    "9. Hình thức xác nhận bằng chữ ký điện tử an toàn…" và "c) Giải pháp phát hiện tấn công
    giả mạo thông tin sinh trắc học…" (điểm c khoản 5).
    """
    clauses = [u for u in units if u.level is UnitLevel.CLAUSE and u.article == "Điều 11"]
    assert len(clauses) == 11
    assert "chữ ký điện tử an toàn" in _by_path(units, f"{DOC}/D11/K9").text
    assert _by_path(units, f"{DOC}/D11/K5/Pc").text.startswith(
        "Giải pháp phát hiện tấn công giả mạo thông tin sinh trắc học"
    )
    # Khoản 8 cũ là "chữ ký điện tử" — TT 77 thay bằng hình thức PGP.
    assert "chữ ký điện tử" in _by_path(units, f"{DOC}/D11/K8").text


def test_tach_duoc_bon_phu_luc(units):
    """TT 77 thay thế Phụ lục 01, 02, 04 nên bản gốc phải có đơn vị phụ lục để Node 2 áp vào."""
    phu_luc = [u for u in units if u.level is UnitLevel.APPENDIX]
    assert [u.article for u in phu_luc] == [
        "Phụ lục số 01",
        "Phụ lục số 02",
        "Phụ lục số 03",
        "Phụ lục số 04",
    ]


def test_phu_luc_giu_duoc_noi_dung_trong_bang(units):
    """Nội dung quy định của phụ lục nằm trong bảng, không phải trong đoạn văn."""
    pl01 = _by_path(units, f"{DOC}/PL01")
    assert "PHÂN LOẠI GIAO DỊCH" in pl01.text
    assert "|" in pl01.text
    assert pl01.clause is None


def test_bo_phan_dau_va_can_cu(units):
    """Bảng đầu văn bản và các dòng 'Căn cứ ...' không được thành đơn vị pháp lý."""
    assert not [u for u in units if u.text and "Căn cứ Luật" in u.text]
    assert not [u for u in units if u.text and "CỘNG HÒA XÃ HỘI CHỦ NGHĨA" in u.text]


def test_moi_don_vi_co_text(units):
    assert not [u for u in units if not u.text or not u.text.strip()]


def test_moi_don_vi_co_version_va_hieu_luc(units):
    assert all(u.version == 1 for u in units)
    assert all(u.effective_from == date(2025, 1, 1) for u in units)
    assert all(u.introduced_by == DOC for u in units)


def test_unit_path_khong_trung(units):
    paths = [u.unit_path for u in units]
    assert len(paths) == len(set(paths))


# Mọi đích `modify` của TT 77/2025 theo docs/legal-text-patterns.md mục 5. Các đích `add`
# (khoản 11 Điều 2, khoản 1a Điều 8, khoản 1a Điều 23, điểm d khoản 1 Điều 1) cố tình không có
# ở đây vì chúng chưa tồn tại trong bản gốc — đó là việc của Node 2.
_TT77_MODIFY_TARGETS = [
    "D1/K2",
    "D3/K3/Pa",
    "D7/K3/Pc",
    "D7/K6/Pg",
    "D7/K8/Pb",
    "D8/K4",
    "D8/K5",
    "D10/K1/Pa",
    "D10/K1/Pd",
    "D10/K2",
    "D11/K5/Pc",
    "D11/K8",
    "D11/K9",
    "D21",
    "PL01",
    "PL02",
    "PL04",
]


@pytest.mark.parametrize("target", _TT77_MODIFY_TARGETS)
def test_dinh_vi_duoc_moi_dich_tt77_sua(units, target):
    """Node 2 chỉ hợp nhất được nếu mọi đơn vị bị TT 77 sửa đều tách ra được từ bản gốc."""
    unit = _by_path(units, f"{DOC}/{target}")
    assert unit.text
