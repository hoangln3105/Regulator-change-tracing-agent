"""Độ đồng thuận giữa hai lần gán nhãn của cùng một người (intra-annotator agreement).

Đồ án có **một** người gán nhãn nên không đo được inter-annotator agreement. Phương án thay thế:
gán lại một mẫu sau ~2 tuần, không xem nhãn cũ, rồi báo cáo Cohen's kappa. Kappa trừ đi phần
đồng thuận do ngẫu nhiên — cần thiết vì `none` chiếm đa số, và một người luôn đoán `none` cũng
đạt tỷ lệ trùng rất cao mà không chứng minh được gì.
"""

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, field

from regchange.schemas import ImpactLevel
from regchange.schemas.pair import PairLabel


def cohen_kappa(a: Sequence[str], b: Sequence[str]) -> float:
    """Cohen's kappa cho hai chuỗi nhãn đã ghép cặp theo thứ tự.

    Quy ước khi `pe == 1` (cả hai lần chỉ dùng một nhãn duy nhất): trả về 1.0. Lúc đó công thức
    chia cho 0, nhưng hai lần gán **trùng tuyệt đối**, nên báo 0.0 sẽ sai hẳn về mặt ý nghĩa.
    """
    if len(a) != len(b):
        raise ValueError(f"hai lần gán khác số lượng nhãn: {len(a)} và {len(b)}")
    if not a:
        raise ValueError("không có nhãn nào để so")

    n = len(a)
    po = sum(x == y for x, y in zip(a, b, strict=True)) / n

    dem_a, dem_b = Counter(a), Counter(b)
    pe = sum(dem_a[nhan] * dem_b[nhan] for nhan in set(dem_a) | set(dem_b)) / (n * n)

    if pe == 1.0:
        return 1.0
    return (po - pe) / (1 - pe)


@dataclass
class AgreementScore:
    kappa: float
    ty_le_trung: float
    """Tỷ lệ trùng thô. Luôn báo cùng kappa: kappa thấp mà tỷ lệ trùng cao nghĩa là nhãn lệch."""
    so_cap: int
    bat_dong: list[tuple[str, str, ImpactLevel, ImpactLevel]] = field(default_factory=list)
    """(change_id, process_id, nhãn vòng 1, nhãn vòng 2) — đọc lại để sửa hướng dẫn gán nhãn."""

    def __str__(self) -> str:
        return (
            f"kappa={self.kappa:.3f} trùng={self.ty_le_trung:.1%} "
            f"trên {self.so_cap} cặp, {len(self.bat_dong)} cặp bất đồng"
        )


def do_dong_thuan(vong1: Sequence[PairLabel], vong2: Sequence[PairLabel]) -> AgreementScore:
    """So hai lần gán. Chỉ tính các cặp **có mặt ở cả hai vòng**.

    Lần gán lại chỉ lấy 30 trong 160 cặp; 130 cặp còn lại không được tính là bất đồng.
    """
    bang1 = {n.cap: n for n in vong1}
    chung = [n for n in vong2 if n.cap in bang1]
    if not chung:
        raise ValueError("không có cặp nào xuất hiện ở cả hai vòng gán")

    a = [bang1[n.cap].impact_level.value for n in chung]
    b = [n.impact_level.value for n in chung]

    return AgreementScore(
        kappa=cohen_kappa(a, b),
        ty_le_trung=sum(x == y for x, y in zip(a, b, strict=True)) / len(chung),
        so_cap=len(chung),
        bat_dong=[
            (n.change_id, n.process_id, bang1[n.cap].impact_level, n.impact_level)
            for n in chung
            if bang1[n.cap].impact_level is not n.impact_level
        ],
    )
