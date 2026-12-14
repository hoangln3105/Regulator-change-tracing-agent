"""Node 1 — tách văn bản sửa đổi thành danh sách ChangeRecord, chạy trên TT 77/2025 thật.

LƯU Ý VỀ PHƯƠNG PHÁP: các kỳ vọng dưới đây lấy từ `docs/legal-text-patterns.md` mục 5 — phần
khảo sát tay của tác giả. Vì Node 1 được phát triển dựa trên bản khảo sát đó, **TT 77 là tập
phát triển (dev), không phải tập kiểm thử**. Recall đo trên chính TT 77 sẽ cao hơn thực tế; con
số báo cáo được phải đo trên sự kiện giữ riêng chưa dùng để chỉnh quy tắc.
"""

from datetime import date
from pathlib import Path

import pytest

from regchange.ingestion.loader import load_docx
from regchange.nodes.n1_change_extraction import extract_changes
from regchange.schemas import ChangeType

DOCX = Path("data/raw/legal/77_2025_TT-NHNN.docx")
SRC = "77/2025/TT-NHNN"
DICH = "50/2024/TT-NHNN"


@pytest.fixture(scope="module")
def changes():
    return extract_changes(load_docx(DOCX), source_document=SRC, target_document=DICH)


def _loc(changes, article, clause=None, point=None):
    found = [
        c
        for c in changes
        if c.affected_article == article
        and c.affected_clause == clause
        and c.affected_point == point
    ]
    assert len(found) == 1, f"mong đợi 1 bản ghi cho {article}/{clause}/{point}, có {len(found)}"
    return found[0]


def test_tach_du_21_thay_doi(changes):
    assert len(changes) == 21


def test_bo_qua_dieu_khong_phai_lenh_sua_doi(changes):
    """Điều 11 (trách nhiệm) và Điều 12 (hiệu lực) không sinh thay đổi nào."""
    assert not [c for c in changes if c.source_location in ("Điều 11", "Điều 12")]


def test_dang_a_tieu_de_gom_nhieu_lenh_con(changes):
    """ "Điều 4. Sửa đổi, bổ sung một số điểm, khoản của Điều 7" → 3 lệnh con, không phải 1."""
    cua_dieu_4 = [c for c in changes if c.source_location.startswith("Điều 4")]
    assert len(cua_dieu_4) == 3
    assert {c.affected_clause for c in cua_dieu_4} == {"Khoản 3", "Khoản 6", "Khoản 8"}
    assert all(c.affected_article == "Điều 7" for c in cua_dieu_4)


def test_dang_b_tieu_de_dieu_chinh_la_lenh(changes):
    """ "Điều 2. Bổ sung khoản 11 Điều 2" — không có "như sau", nội dung theo ngay sau."""
    c = _loc(changes, "Điều 2", "Khoản 11")
    assert c.change_type is ChangeType.ADD
    assert c.source_location == "Điều 2"
    assert c.new_text.startswith("11.")


def test_bo_sung_vao_sau_lay_khoan_moi_khong_lay_khoan_moc(changes):
    """ "Bổ sung khoản 1a vào sau khoản 1 Điều 8" nhắm khoản 1a, không nhắm khoản 1."""
    c = _loc(changes, "Điều 8", "Khoản 1a")
    assert c.change_type is ChangeType.ADD
    assert not [
        x for x in changes if x.affected_article == "Điều 8" and x.affected_clause == "Khoản 1"
    ]


def test_sua_toan_bo_mot_dieu(changes):
    """ "Điều 8. Sửa đổi, bổ sung Điều 21" — đích là cả Điều, không có khoản."""
    c = _loc(changes, "Điều 21")
    assert c.change_type is ChangeType.MODIFY
    assert c.affected_clause is None


def test_thay_the_phu_luc_mot_cau_sinh_ba_ban_ghi(changes):
    """ "Thay thế Phụ lục số 01, 02, 04 ... bằng ..." là ba thay đổi, không phải một."""
    phu_luc = [c for c in changes if c.change_type is ChangeType.REPLACE]
    assert len(phu_luc) == 3
    assert {c.affected_article for c in phu_luc} == {
        "Phụ lục số 01",
        "Phụ lục số 02",
        "Phụ lục số 04",
    }
    assert all(c.affected_clause is None for c in phu_luc)


def test_new_text_lay_nguyen_van_trong_ngoac_kep(changes):
    c = _loc(changes, "Điều 8", "Khoản 5")
    assert c.change_type is ChangeType.MODIFY
    assert c.new_text.startswith("5.")
    assert "“" not in c.new_text and "”" not in c.new_text


def test_moc_hieu_luc_mac_dinh_la_01_03_2026(changes):
    c = _loc(changes, "Điều 8", "Khoản 5")
    assert [(p.effective_date, p.applicable_subject) for p in c.effective] == [
        (date(2026, 3, 1), "all")
    ]


def test_ngoai_le_ba_moc_cho_thay_doi_thuoc_dieu_3_va_dieu_10_cua_tt77(changes):
    """TT 77 Điều 12 cho Điều 3 và Điều 10 của chính nó hai mốc muộn hơn, theo đối tượng."""
    c = _loc(changes, "Điều 3", "Khoản 3", "Điểm a")  # do TT 77 Điều 3 sinh ra
    moc = {p.applicable_subject: p.effective_date for p in c.effective}
    assert moc == {
        "all": date(2026, 3, 1),
        "don_vi_ca_nhan_va_to_chuc": date(2026, 7, 1),
        "don_vi_chi_to_chuc": date(2026, 10, 1),
    }


def test_phu_luc_cung_mang_ba_moc(changes):
    """Phụ lục do TT 77 Điều 10 thay thế nên cũng thuộc diện ngoại lệ."""
    c = _loc(changes, "Phụ lục số 01")
    assert len(c.effective) == 3


def test_thay_doi_thuong_chi_co_mot_moc(changes):
    c = _loc(changes, "Điều 11", "Khoản 9")
    assert len(c.effective) == 1


def test_change_id_khong_trung(changes):
    ids = [c.change_id for c in changes]
    assert len(ids) == len(set(ids))
