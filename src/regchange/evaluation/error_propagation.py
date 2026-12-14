"""Phân tích lỗi lan truyền giữa các node.

Vì các node phụ thuộc tuần tự trong phạm vi một điều khoản, lỗi ở đầu chuỗi làm mất toàn bộ phần
việc phía sau. Hai phép đo ở đây tách hai loại đóng góp:

- `lan_truyen_tu_node1` — so kết quả chạy trên **nhãn gold** với kết quả chạy trên **đầu ra
  Node 1**. Chênh lệch chính là phần việc mất đi vì Node 1 đọc sai, không phải vì Node 3–4 kém.
- `dong_gop_node5` — so M1 (tắt kiểm chứng) với M2. Chênh lệch là số dòng Node 5 chặn được trước
  khi tới tay người phê duyệt.
"""

from collections.abc import Sequence
from dataclasses import dataclass, field

from regchange.schemas import ImpactRecord


def _khoa(record: ImpactRecord) -> str:
    return f"{record.change_id}__{record.process_id}"


@dataclass
class LanTruyen:
    so_dong_gold: int
    so_dong_node1: int
    so_dong_mat: int
    """Dòng có khi chạy trên nhãn gold nhưng mất khi chạy qua Node 1."""
    so_dong_thua: int
    """Dòng chỉ xuất hiện khi chạy qua Node 1 — bắt nguồn từ thay đổi Node 1 nhận nhầm."""
    ty_le_mat: float
    thay_doi_mat_hoan_toan: list[str] = field(default_factory=list)
    """`change_id` mất **toàn bộ** dòng tác động — dấu hiệu Node 1 bỏ sót hẳn một thay đổi."""


def lan_truyen_tu_node1(
    tren_gold: Sequence[ImpactRecord], tren_node1: Sequence[ImpactRecord]
) -> LanTruyen:
    khoa_gold = {_khoa(r) for r in tren_gold}
    khoa_node1 = {_khoa(r) for r in tren_node1}
    mat = khoa_gold - khoa_node1

    thay_doi_node1 = {r.change_id for r in tren_node1}
    mat_hoan_toan = sorted({r.change_id for r in tren_gold if r.change_id not in thay_doi_node1})

    return LanTruyen(
        so_dong_gold=len(khoa_gold),
        so_dong_node1=len(khoa_node1),
        so_dong_mat=len(mat),
        so_dong_thua=len(khoa_node1 - khoa_gold),
        ty_le_mat=len(mat) / len(khoa_gold) if khoa_gold else 0.0,
        thay_doi_mat_hoan_toan=mat_hoan_toan,
    )


@dataclass
class DongGopNode5:
    so_dong_m1: int
    so_dong_m2_dat: int
    """Dòng đạt `verified`, tức được vào phiếu tác động chính thức."""
    so_dong_bi_chan: int
    ty_le_bi_chan: float
    dong_bi_chan: list[str] = field(default_factory=list)


def dong_gop_node5(m1: Sequence[ImpactRecord], m2: Sequence[ImpactRecord]) -> DongGopNode5:
    """Số dòng M1 để lọt mà M2 giữ lại.

    So theo khóa (thay đổi × quy trình) chứ không so theo số lượng: hai cấu hình có thể sinh ra
    cùng số dòng mà khác nhau ở chỗ dòng nào được phép tới tay người duyệt.
    """
    lot_o_m1 = {_khoa(r) for r in m1}
    dat_o_m2 = {_khoa(r) for r in m2 if r.is_ready_for_review}
    bi_chan = sorted(lot_o_m1 - dat_o_m2)

    return DongGopNode5(
        so_dong_m1=len(lot_o_m1),
        so_dong_m2_dat=len(dat_o_m2),
        so_dong_bi_chan=len(bi_chan),
        ty_le_bi_chan=len(bi_chan) / len(lot_o_m1) if lot_o_m1 else 0.0,
        dong_bi_chan=bi_chan,
    )
