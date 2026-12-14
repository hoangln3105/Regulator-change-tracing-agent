"""Độ đồng thuận giữa lần gán đầu và lần gán lại sau ~2 tuần (intra-annotator agreement).

Đồ án chỉ có một người gán nhãn, nên không đo được inter-annotator agreement. Thay thế duy nhất
còn lại là tự gán lại một mẫu sau một khoảng đủ dài để quên, rồi báo cáo Cohen's kappa. Con số
này là thứ người phản biện sẽ hỏi đầu tiên về chất lượng bộ nhãn.
"""

from datetime import date

import pytest

from regchange.evaluation.agreement import cohen_kappa, do_dong_thuan
from regchange.schemas import ImpactLevel, PairLabel


def nhan(change_id: str, process_id: str, muc: ImpactLevel, round: int = 1) -> PairLabel:
    return PairLabel(
        change_id=change_id,
        process_id=process_id,
        impact_level=muc,
        affected_section=["Bước 1"] if muc is ImpactLevel.MUST_CHANGE else [],
        reason="…",
        annotated_on=date(2026, 11, 20),
        round=round,
    )


def test_kappa_bang_mot_khi_trung_hoan_toan():
    a = ["must_change", "review", "none", "none"]
    assert cohen_kappa(a, list(a)) == pytest.approx(1.0)


def test_kappa_bang_khong_khi_dong_thuan_dung_bang_ngau_nhien():
    """Hai lần gán độc lập, mỗi lần 50/50 và không liên quan nhau."""
    a = ["must_change", "must_change", "none", "none"]
    b = ["must_change", "none", "must_change", "none"]

    assert cohen_kappa(a, b) == pytest.approx(0.0)


def test_kappa_am_khi_bat_dong_hon_ca_ngau_nhien():
    a = ["must_change", "must_change", "none", "none"]
    b = ["none", "none", "must_change", "must_change"]

    assert cohen_kappa(a, b) < 0


def test_kappa_bang_mot_khi_ca_hai_lan_deu_gan_mot_nhan_duy_nhat():
    """po = pe = 1 nên công thức chia cho 0. Quy ước: trùng tuyệt đối thì kappa = 1."""
    a = ["none", "none", "none"]
    assert cohen_kappa(a, list(a)) == pytest.approx(1.0)


def test_do_dai_khac_nhau_bi_bao_loi():
    with pytest.raises(ValueError, match="số lượng"):
        cohen_kappa(["none"], ["none", "none"])


def test_do_dong_thuan_ghep_theo_cap_chu_khong_theo_thu_tu_dong():
    """Công cụ gán lại xáo thứ tự để tránh nhớ bài, nên hai file không cùng thứ tự dòng."""
    vong1 = [
        nhan("C1", "P1", ImpactLevel.MUST_CHANGE),
        nhan("C2", "P2", ImpactLevel.NONE),
    ]
    vong2 = [
        nhan("C2", "P2", ImpactLevel.NONE, round=2),
        nhan("C1", "P1", ImpactLevel.MUST_CHANGE, round=2),
    ]

    kq = do_dong_thuan(vong1, vong2)

    assert kq.so_cap == 2
    assert kq.kappa == pytest.approx(1.0)
    assert kq.ty_le_trung == pytest.approx(1.0)


def test_do_dong_thuan_chi_tinh_cap_co_o_ca_hai_vong():
    """Lần gán lại chỉ lấy 30 cặp trong 160; 130 cặp còn lại không được tính là bất đồng."""
    vong1 = [
        nhan("C1", "P1", ImpactLevel.MUST_CHANGE),
        nhan("C2", "P2", ImpactLevel.NONE),
        nhan("C3", "P3", ImpactLevel.REVIEW),
    ]
    vong2 = [nhan("C1", "P1", ImpactLevel.MUST_CHANGE, round=2)]

    kq = do_dong_thuan(vong1, vong2)

    assert kq.so_cap == 1
    assert kq.ty_le_trung == pytest.approx(1.0)


def test_do_dong_thuan_liet_ke_cap_bat_dong_de_doc_lai():
    """Danh sách bất đồng là dữ liệu để sửa hướng dẫn gán nhãn, không chỉ để báo cáo một số."""
    vong1 = [nhan("C1", "P1", ImpactLevel.MUST_CHANGE), nhan("C2", "P2", ImpactLevel.NONE)]
    vong2 = [
        nhan("C1", "P1", ImpactLevel.REVIEW, round=2),
        nhan("C2", "P2", ImpactLevel.NONE, round=2),
    ]

    kq = do_dong_thuan(vong1, vong2)

    assert kq.ty_le_trung == pytest.approx(0.5)
    assert kq.bat_dong == [("C1", "P1", ImpactLevel.MUST_CHANGE, ImpactLevel.REVIEW)]


def test_do_dong_thuan_khong_co_cap_chung_thi_bao_loi():
    """Im lặng trả kappa = 0 sẽ bị đọc nhầm thành "gán nhãn rất tệ"."""
    with pytest.raises(ValueError, match="không có cặp"):
        do_dong_thuan([nhan("C1", "P1", ImpactLevel.NONE)], [nhan("C9", "P9", ImpactLevel.NONE, 2)])
