"""Metric cho Node 1 (phát hiện thay đổi) và Node 3 (truy xuất quy trình bị ảnh hưởng)."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

from regchange.schemas import ChangeRecord


def khoa_thay_doi(change: ChangeRecord) -> str:
    """Hai thay đổi được coi là một khi trùng đích **và** trùng loại.

    Loại phải vào khóa: `modify` và `add` tại cùng vị trí là hai kết luận pháp lý khác nhau —
    một bên sửa điều khoản đang có, một bên thêm điều khoản mới.
    """
    return "|".join(
        [
            change.target_document,
            change.affected_article,
            str(change.affected_clause),
            str(change.affected_point),
            change.change_type.value,
        ]
    )


@dataclass
class ChangeScore:
    precision: float
    recall: float
    f1: float
    tp: int
    fp: int
    fn: int
    bo_sot: list[str] = field(default_factory=list)
    """Thay đổi có trong nhãn gold nhưng hệ thống không phát hiện — mất toàn bộ tác động phía sau."""
    bat_nham: list[str] = field(default_factory=list)
    """Thay đổi hệ thống báo nhưng không có thật."""


def score_changes(pred: Sequence[ChangeRecord], gold: Sequence[ChangeRecord]) -> ChangeScore:
    khoa_pred = {khoa_thay_doi(c) for c in pred}
    khoa_gold = {khoa_thay_doi(c) for c in gold}

    tp = len(khoa_pred & khoa_gold)
    fp = len(khoa_pred - khoa_gold)
    fn = len(khoa_gold - khoa_pred)

    precision = tp / len(khoa_pred) if khoa_pred else 0.0
    recall = tp / len(khoa_gold) if khoa_gold else 1.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0

    return ChangeScore(
        precision=precision,
        recall=recall,
        f1=f1,
        tp=tp,
        fp=fp,
        fn=fn,
        bo_sot=sorted(khoa_gold - khoa_pred),
        bat_nham=sorted(khoa_pred - khoa_gold),
    )


def recall_at_k(
    xep_hang: Mapping[str, Sequence[str]], gold: Mapping[str, set[str]], k: int
) -> float:
    """Recall@k trung bình trên các thay đổi có ít nhất một quy trình bị ảnh hưởng.

    Thay đổi không ảnh hưởng quy trình nào bị bỏ qua: chia cho 0 không có nghĩa, và chúng được
    tính ở precision chứ không phải ở đây.
    """
    diem = [
        len(set(xep_hang.get(change_id, [])[:k]) & lien_quan) / len(lien_quan)
        for change_id, lien_quan in gold.items()
        if lien_quan
    ]
    return sum(diem) / len(diem) if diem else 0.0
