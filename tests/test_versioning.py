"""Kho phiên bản: trả lời "đơn vị này có nội dung gì, tại ngày X, với đối tượng áp dụng Y".

Ca khó thật của case study: TT 77/2025 sửa TT 50/2024 với ba mốc — 01/03/2026 cho mọi đối tượng,
01/07/2026 cho đơn vị phục vụ cả cá nhân và tổ chức, 01/10/2026 cho đơn vị chỉ phục vụ tổ chức.
Nghĩa là trong khoảng 03/2026–10/2026, cùng một khoản có hai nội dung khác nhau tùy đối tượng.
"""

from datetime import date

from regchange.schemas import LegalUnitVersion, UnitLevel
from regchange.storage.versioning import VersionStore

PATH = "50/2024/TT-NHNN/D8/K5"
CHI_TO_CHUC = "don_vi_chi_to_chuc"


def _v(
    version: int,
    text: str,
    effective_from: date,
    effective_to: date | None = None,
    subject: str = "all",
) -> LegalUnitVersion:
    return LegalUnitVersion(
        unit_path=PATH,
        document="50/2024/TT-NHNN",
        level=UnitLevel.CLAUSE,
        article="Điều 8",
        clause="Khoản 5",
        text=text,
        version=version,
        effective_from=effective_from,
        effective_to=effective_to,
        applicable_subject=subject,
        introduced_by="50/2024/TT-NHNN" if version == 1 else "77/2025/TT-NHNN",
    )


CU = "Không cho phép chức năng ghi nhớ mã khóa bí mật truy cập."
MOI = "Không cho phép chức năng ghi nhớ mã khóa bí mật truy cập và tên đăng nhập."


def test_tra_ve_phien_ban_dang_hieu_luc():
    store = VersionStore(
        [_v(1, CU, date(2025, 1, 1), date(2026, 3, 1)), _v(2, MOI, date(2026, 3, 1))]
    )
    assert store.unit_at(PATH, date(2026, 2, 28)).text == CU
    assert store.unit_at(PATH, date(2026, 3, 1)).text == MOI
    assert store.unit_at(PATH, date(2027, 1, 1)).text == MOI


def test_truoc_moc_hieu_luc_dau_tien_tra_ve_none():
    store = VersionStore([_v(1, CU, date(2025, 1, 1))])
    assert store.unit_at(PATH, date(2024, 12, 31)) is None


def test_unit_khong_ton_tai_tra_ve_none():
    store = VersionStore([_v(1, CU, date(2025, 1, 1))])
    assert store.unit_at("50/2024/TT-NHNN/D99/K1", date(2026, 1, 1)) is None


def test_doi_tuong_co_lich_rieng_van_theo_noi_dung_cu():
    """Đơn vị chỉ phục vụ tổ chức áp dụng nội dung mới từ 01/10/2026, không phải 01/03/2026.

    Node 2 phải sinh đủ hai dòng thời gian: lịch "all" và lịch riêng của đối tượng.
    """
    store = VersionStore(
        [
            _v(1, CU, date(2025, 1, 1), date(2026, 3, 1)),
            _v(2, MOI, date(2026, 3, 1)),
            _v(1, CU, date(2025, 1, 1), date(2026, 10, 1), subject=CHI_TO_CHUC),
            _v(2, MOI, date(2026, 10, 1), subject=CHI_TO_CHUC),
        ]
    )
    # Cùng ngày 01/05/2026, hai đối tượng thấy hai nội dung khác nhau.
    assert store.unit_at(PATH, date(2026, 5, 1)).text == MOI
    assert store.unit_at(PATH, date(2026, 5, 1), subject=CHI_TO_CHUC).text == CU
    assert store.unit_at(PATH, date(2026, 11, 1), subject=CHI_TO_CHUC).text == MOI


def test_doi_tuong_khong_co_lich_rieng_dung_lich_chung():
    store = VersionStore(
        [_v(1, CU, date(2025, 1, 1), date(2026, 3, 1)), _v(2, MOI, date(2026, 3, 1))]
    )
    assert store.unit_at(PATH, date(2026, 5, 1), subject=CHI_TO_CHUC).text == MOI


def test_phien_ban_bi_bai_bo_tra_ve_text_none():
    """Bãi bỏ được biểu diễn bằng một phiên bản có text = None, không phải bằng việc xóa dòng."""
    store = VersionStore(
        [_v(1, CU, date(2025, 1, 1), date(2026, 3, 1)), _v(2, None, date(2026, 3, 1))]
    )
    unit = store.unit_at(PATH, date(2026, 5, 1))
    assert unit is not None
    assert unit.text is None
