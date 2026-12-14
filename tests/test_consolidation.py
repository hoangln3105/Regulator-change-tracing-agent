"""Node 2 — hợp nhất thay đổi vào văn bản gốc, gắn ngày hiệu lực theo từng đơn vị.

Node 2 là node xác định (không dùng LLM): cùng đầu vào phải luôn cho cùng kết quả, vì Node 5
so khớp trích dẫn với kết quả này và vì kiểm toán phải đối chiếu lại được.
"""

from datetime import date

import pytest

from regchange.nodes.n2_consolidation import consolidate
from regchange.schemas import ChangeRecord, ChangeType, EffectivePeriod, LegalUnitVersion, UnitLevel
from regchange.storage.versioning import VersionStore

DOC = "50/2024/TT-NHNN"
SRC = "77/2025/TT-NHNN"
K5 = f"{DOC}/D8/K5"
CHI_TO_CHUC = "don_vi_chi_to_chuc"
CA_NHAN_VA_TO_CHUC = "don_vi_ca_nhan_va_to_chuc"

CU = "Không cho phép chức năng ghi nhớ mã khóa bí mật truy cập."
MOI = "Không cho phép chức năng ghi nhớ mã khóa bí mật truy cập và tên đăng nhập."


def _goc(path: str, text: str, clause: str = "Khoản 5") -> LegalUnitVersion:
    return LegalUnitVersion(
        unit_path=path,
        document=DOC,
        level=UnitLevel.CLAUSE,
        article="Điều 8",
        clause=clause,
        text=text,
        version=1,
        effective_from=date(2025, 1, 1),
        introduced_by=DOC,
    )


def _thay_doi(
    change_type: ChangeType = ChangeType.MODIFY,
    clause: str | None = "Khoản 5",
    point: str | None = None,
    new_text: str | None = MOI,
    effective: list[EffectivePeriod] | None = None,
) -> ChangeRecord:
    return ChangeRecord(
        change_id="TT77_2025_D8_K5",
        source_document=SRC,
        source_location="Điều 5, Khoản 3",
        target_document=DOC,
        change_type=change_type,
        affected_article="Điều 8",
        affected_clause=clause,
        affected_point=point,
        new_text=new_text,
        effective=effective or [EffectivePeriod(effective_date=date(2026, 3, 1))],
    )


def test_modify_sinh_phien_ban_moi_va_dong_phien_ban_cu():
    store = VersionStore(consolidate([_goc(K5, CU)], [_thay_doi()]))
    assert store.unit_at(K5, date(2026, 2, 28)).text == CU
    assert store.unit_at(K5, date(2026, 3, 1)).text == MOI
    assert store.unit_at(K5, date(2026, 3, 1)).introduced_by == SRC
    assert store.unit_at(K5, date(2026, 3, 1)).version == 2


def test_add_sinh_don_vi_chua_tung_ton_tai():
    """TT 77 "Bổ sung khoản 1a vào sau khoản 1 Điều 8" — trước ngày hiệu lực, khoản này chưa có."""
    change = _thay_doi(ChangeType.ADD, clause="Khoản 1a", new_text="Nội dung khoản 1a.")
    store = VersionStore(
        consolidate([_goc(f"{DOC}/D8/K1", "Nội dung khoản 1.", "Khoản 1")], [change])
    )
    path = f"{DOC}/D8/K1a"
    assert store.unit_at(path, date(2026, 2, 28)) is None
    assert store.unit_at(path, date(2026, 3, 1)).text == "Nội dung khoản 1a."
    assert store.unit_at(path, date(2026, 3, 1)).version == 1


def test_repeal_sinh_phien_ban_text_none():
    change = _thay_doi(ChangeType.REPEAL, new_text=None)
    store = VersionStore(consolidate([_goc(K5, CU)], [change]))
    assert store.unit_at(K5, date(2026, 2, 28)).text == CU
    assert store.unit_at(K5, date(2026, 3, 1)).text is None


def test_moc_rieng_theo_doi_tuong_sinh_du_dong_thoi_gian():
    """Ca ba mốc của TT 77: cùng một ngày, hai đối tượng phải thấy hai nội dung khác nhau."""
    change = _thay_doi(
        effective=[
            EffectivePeriod(effective_date=date(2026, 3, 1)),
            EffectivePeriod(effective_date=date(2026, 7, 1), applicable_subject=CA_NHAN_VA_TO_CHUC),
            EffectivePeriod(effective_date=date(2026, 10, 1), applicable_subject=CHI_TO_CHUC),
        ]
    )
    store = VersionStore(consolidate([_goc(K5, CU)], [change]))

    ngay = date(2026, 5, 1)
    assert store.unit_at(K5, ngay).text == MOI  # đối tượng chung: đã áp dụng
    assert store.unit_at(K5, ngay, CA_NHAN_VA_TO_CHUC).text == CU  # còn 2 tháng nữa
    assert store.unit_at(K5, ngay, CHI_TO_CHUC).text == CU  # còn 5 tháng nữa

    assert store.unit_at(K5, date(2026, 8, 1), CA_NHAN_VA_TO_CHUC).text == MOI
    assert store.unit_at(K5, date(2026, 8, 1), CHI_TO_CHUC).text == CU
    assert store.unit_at(K5, date(2026, 11, 1), CHI_TO_CHUC).text == MOI


def test_khong_dung_den_don_vi_khong_bi_sua():
    khac = _goc(f"{DOC}/D8/K4", "Nội dung khoản 4.", "Khoản 4")
    ket_qua = consolidate([_goc(K5, CU), khac], [_thay_doi()])
    con_lai = [u for u in ket_qua if u.unit_path == f"{DOC}/D8/K4"]
    assert len(con_lai) == 1
    assert con_lai[0] == khac


def test_sua_don_vi_khong_ton_tai_thi_bao_loi():
    """Node 1 nhận nhầm đích là lỗi phải lộ ra, không được im lặng làm mất thay đổi."""
    with pytest.raises(ValueError, match="không tìm thấy"):
        consolidate([_goc(K5, CU)], [_thay_doi(clause="Khoản 99")])


def test_ket_qua_lap_lai_duoc():
    """Node xác định: chạy hai lần trên cùng đầu vào phải cho kết quả giống hệt."""
    lan_1 = consolidate([_goc(K5, CU)], [_thay_doi()])
    lan_2 = consolidate([_goc(K5, CU)], [_thay_doi()])
    assert lan_1 == lan_2
