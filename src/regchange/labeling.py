"""Trạng thái của một phiên gán nhãn tầng 2: còn cặp nào, và gán lại những cặp nào.

Tách khỏi `scripts/label_pairs.py` để test được mà không cần giả lập bàn phím. Hai hàm ở đây
quyết định đúng hai thứ dễ hỏng nhất của việc gán nhãn tay kéo dài nhiều buổi: nối tiếp đúng chỗ
đã dừng, và chọn mẫu gán lại lặp lại được.
"""

import random
from collections.abc import Sequence

from regchange.schemas import ChangeRecord, InternalProcess
from regchange.schemas.pair import PairLabel


def cap_can_gan(
    changes: Sequence[ChangeRecord],
    processes: Sequence[InternalProcess],
    da_gan: Sequence[PairLabel],
) -> list[tuple[str, str]]:
    """Các cặp chưa gán, nhóm theo thay đổi.

    Nhóm theo thay đổi chứ không theo quy trình: người gán đọc nội dung điều khoản **một lần**
    rồi duyệt hết 20 quy trình, thay vì đọc lại điều khoản cho từng cặp.
    """
    xong = {n.cap for n in da_gan}
    return [
        (c.change_id, p.process_id)
        for c in changes
        for p in processes
        if (c.change_id, p.process_id) not in xong
    ]


def chon_mau_gan_lai(da_gan: Sequence[PairLabel], so_luong: int, seed: int) -> list[PairLabel]:
    """Chọn ngẫu nhiên các cặp để gán lại, chỉ trong **lần gán đầu**.

    Lấy nhầm nhãn vòng 2 thì kappa đang so vòng 2 với chính nó. Mẫu được sắp xếp trước khi bốc
    nên kết quả chỉ phụ thuộc `seed`, không phụ thuộc thứ tự dòng trong file.
    """
    vong_mot = sorted((n for n in da_gan if n.round == 1), key=lambda n: n.cap)
    return random.Random(seed).sample(vong_mot, min(so_luong, len(vong_mot)))
