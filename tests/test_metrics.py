"""Hàm đo cho Node 1 (phát hiện thay đổi) và Node 3 (truy xuất quy trình)."""

from datetime import date

from regchange.evaluation.metrics import recall_at_k, score_changes
from regchange.schemas import ChangeRecord, ChangeType, EffectivePeriod


def _c(article: str, clause: str | None = None, ctype: ChangeType = ChangeType.MODIFY):
    return ChangeRecord(
        change_id=f"X_{article}_{clause}",
        source_document="77/2025/TT-NHNN",
        source_location="Điều 1",
        target_document="50/2024/TT-NHNN",
        change_type=ctype,
        affected_article=article,
        affected_clause=clause,
        new_text="nội dung",
        effective=[EffectivePeriod(effective_date=date(2026, 3, 1))],
    )


def test_khop_hoan_toan():
    gold = [_c("Điều 8", "Khoản 5"), _c("Điều 7", "Khoản 3")]
    diem = score_changes(list(gold), gold)
    assert (diem.precision, diem.recall, diem.f1) == (1.0, 1.0, 1.0)


def test_bo_sot_mot_thay_doi_lam_giam_recall():
    gold = [_c("Điều 8", "Khoản 5"), _c("Điều 7", "Khoản 3")]
    diem = score_changes([_c("Điều 8", "Khoản 5")], gold)
    assert diem.recall == 0.5
    assert diem.precision == 1.0
    assert diem.bo_sot == ["50/2024/TT-NHNN|Điều 7|Khoản 3|None|modify"]


def test_bat_nham_mot_thay_doi_lam_giam_precision():
    gold = [_c("Điều 8", "Khoản 5")]
    diem = score_changes([_c("Điều 8", "Khoản 5"), _c("Điều 9", "Khoản 1")], gold)
    assert diem.recall == 1.0
    assert diem.precision == 0.5
    assert diem.bat_nham == ["50/2024/TT-NHNN|Điều 9|Khoản 1|None|modify"]


def test_dung_vi_tri_nhung_sai_loai_thay_doi_la_sai():
    """modify và add ở cùng vị trí là hai kết luận khác nhau về mặt pháp lý."""
    gold = [_c("Điều 8", "Khoản 5", ChangeType.MODIFY)]
    diem = score_changes([_c("Điều 8", "Khoản 5", ChangeType.ADD)], gold)
    assert diem.recall == 0.0
    assert diem.precision == 0.0


def test_gold_rong_thi_recall_bang_1_va_khong_chia_cho_0():
    diem = score_changes([_c("Điều 8", "Khoản 5")], [])
    assert diem.recall == 1.0
    assert diem.precision == 0.0


def test_recall_at_k_chi_tinh_trong_k_dau():
    xep_hang = {"c1": ["QT-01", "QT-02", "QT-03"]}
    gold = {"c1": {"QT-03"}}
    assert recall_at_k(xep_hang, gold, k=2) == 0.0
    assert recall_at_k(xep_hang, gold, k=3) == 1.0


def test_recall_at_k_trung_binh_tren_cac_thay_doi():
    xep_hang = {"c1": ["QT-01"], "c2": ["QT-09"]}
    gold = {"c1": {"QT-01"}, "c2": {"QT-02"}}
    assert recall_at_k(xep_hang, gold, k=1) == 0.5
