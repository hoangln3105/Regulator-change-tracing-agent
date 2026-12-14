"""Trạng thái của một phiên gán nhãn tầng 2: còn cặp nào, và gán lại những cặp nào.

Tách khỏi `scripts/label_pairs.py` để test được mà không cần giả lập bàn phím. Hai hàm ở đây
quyết định đúng hai thứ dễ hỏng nhất của việc gán nhãn tay kéo dài nhiều buổi: nối tiếp đúng chỗ
đã dừng, và chọn mẫu gán lại lặp lại được.
"""

import random
import re
import unicodedata
from collections.abc import Mapping, Sequence
from datetime import date

from regchange.schemas import ChangeRecord, ImpactLevel, InternalProcess
from regchange.schemas.pair import PairLabel
from regchange.textnorm import khoa_so_khop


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


# ── Đường điền bảng ───────────────────────────────────────────────────────────────────────
#
# Công cụ hỏi–đáp trên terminal hợp khi phải cân nhắc từng cặp, nhưng chậm ở phần lớn cặp
# `none` — mà `none` chiếm đa số theo thiết kế. Đường này xuất ra một bảng CSV đã điền sẵn
# `change_id`/`process_id`, người gán chỉ điền mức độ, rồi nhập ngược lại có kiểm tra.

LY_DO_MAC_DINH_NONE = "Điều khoản không điều chỉnh hoạt động nào trong quy trình."

_MUC_DO = {
    "1": ImpactLevel.MUST_CHANGE,
    "2": ImpactLevel.REVIEW,
    "3": ImpactLevel.NONE,
    "must_change": ImpactLevel.MUST_CHANGE,
    "review": ImpactLevel.REVIEW,
    "none": ImpactLevel.NONE,
}


def doc_muc_do(tho: str) -> ImpactLevel:
    """Nhận cả số tắt lẫn tên đầy đủ, vì người điền bảng gõ nhanh hơn là chọn."""
    khoa = tho.strip().lower()
    if khoa not in _MUC_DO:
        raise ValueError(
            f"mức độ {tho!r} không hợp lệ — điền 1/2/3 "
            f"(1 = must_change, 2 = review, 3 = none) hoặc gõ thẳng tên nhãn"
        )
    return _MUC_DO[khoa]


# Thiếu sót không phải lúc nào cũng nằm ở một bước. Khi quy định mới mở rộng diện áp dụng,
# chỗ phải sửa là **câu phạm vi** của quy trình chứ không bước nào sai cả. Ép nó vào một
# `step_id` gần đúng làm hỏng chuẩn mà Node 4 bị chấm: hệ thống chỉ đúng chỗ sẽ bị tính là sai.
MUC_VAN_BAN = ("Mục đích", "Phạm vi")


def _bo_dau(tho: str) -> str:
    """Khóa tra cứu bỏ hẳn dấu: `"Phạm vi"` và `"pham vi"` cùng trỏ về một mục.

    Khác `khoa_so_khop`, hàm đó chỉ chuẩn hóa *vị trí* dấu thanh ("hoà"/"hòa") để so khớp
    nguyên văn pháp lý, nên không nhận được chữ gõ thiếu dấu.
    """
    tach = unicodedata.normalize("NFD", khoa_so_khop(tho))
    return "".join(c for c in tach if not unicodedata.combining(c)).replace("đ", "d")


_MUC_VAN_BAN_TRA = {_bo_dau(m): m for m in MUC_VAN_BAN}


def muc_hop_le(process: InternalProcess) -> set[str]:
    """Tập giá trị `affected_section` hợp lệ của một quy trình: các bước cộng các mục văn bản."""
    return {b.step_id for b in process.steps} | set(MUC_VAN_BAN)


def doc_buoc(tho: str) -> list[str]:
    """`"2,4"` → `["Bước 2", "Bước 4"]`; `"Phạm vi; 5"` → `["Phạm vi", "Bước 5"]`.

    Ngăn cách bằng `,` hoặc `;` — lý do thường chứa dấu phẩy nên người gán hay dùng `;`.
    Tên mục văn bản được nhận cả khi gõ không dấu, và trả về đúng dạng chuẩn.
    """
    ra: list[str] = []
    for phan in re.split(r"[,;]", tho):
        p = phan.strip()
        if not p:
            continue
        if (chuan := _MUC_VAN_BAN_TRA.get(_bo_dau(p))) is not None:
            ra.append(chuan)
        else:
            ra.append(p if p.lower().startswith("bước") else f"Bước {p}")
    return ra


def dong_form_thanh_pair(dong: Mapping[str, str], so_dong: int, ngay: date) -> PairLabel | None:
    """Một dòng bảng → một nhãn. Trả `None` khi dòng chưa điền mức độ.

    Mọi lỗi đều nêu **số dòng**: người gán đang nhìn bảng 81 dòng, báo lỗi không kèm số dòng
    thì họ phải tự dò.
    """
    muc_tho = (dong.get("muc_do") or "").strip()
    if not muc_tho:
        return None

    try:
        muc = doc_muc_do(muc_tho)
    except ValueError as e:
        raise ValueError(f"dòng {so_dong}: {e}") from e

    buoc = doc_buoc(dong.get("buoc") or "")
    ly_do = (dong.get("ly_do") or "").strip()

    if muc is ImpactLevel.NONE:
        ly_do = ly_do or LY_DO_MAC_DINH_NONE
    elif not ly_do:
        raise ValueError(
            f"dòng {so_dong}: nhãn {muc.value} phải ghi lý do — chỉ nhãn none mới được để trống"
        )

    if muc is ImpactLevel.MUST_CHANGE and not buoc:
        raise ValueError(
            f"dòng {so_dong}: nhãn must_change phải ghi bước bị ảnh hưởng vào cột `buoc`. "
            f"Không chỉ ra được bước cụ thể thì theo hướng dẫn phải hạ xuống review (2)."
        )

    return PairLabel(
        change_id=dong["change_id"].strip(),
        process_id=dong["process_id"].strip(),
        impact_level=muc,
        affected_section=buoc,
        reason=ly_do,
        annotated_on=ngay,
    )
