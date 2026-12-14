"""Nạp nhãn tầng 1 (`ChangeRecord`) từ YAML và đối chiếu nguyên văn với văn bản nguồn.

Vì sao YAML chứ không gán nhãn thẳng ra JSONL: trường `new_text` là đoạn trích **nguyên văn**
nhiều dòng của văn bản pháp quy. Viết tay vào JSON nghĩa là tự escape `\\n` và dấu nháy cho từng
bản ghi — đúng chỗ dễ sai nhất, mà sai thì Node 5 chấm độ chính xác trích dẫn trên một chuẩn sai.
YAML có block scalar (`|-`) nên dán thẳng được, và mọi bản ghi dùng chung `defaults`.

Đầu ra vẫn là JSONL: định dạng lưu trữ của golden set không đổi, YAML chỉ là lớp nhập liệu.
"""

from pathlib import Path
from typing import Any

import yaml
from pydantic import ValidationError

from regchange.schemas import ChangeRecord
from regchange.textnorm import khoa_so_khop

MOC_HIEU_LUC: dict[str, list[dict[str, str]]] = {
    "chung": [{"effective_date": "2026-03-01", "applicable_subject": "all"}],
    "ba_moc": [
        {"effective_date": "2026-03-01", "applicable_subject": "all"},
        {"effective_date": "2026-07-01", "applicable_subject": "don_vi_ca_nhan_va_to_chuc"},
        {"effective_date": "2026-10-01", "applicable_subject": "don_vi_chi_to_chuc"},
    ],
}
"""Mốc hiệu lực của TT 77/2025 đặt tên sẵn.

`ba_moc` áp cho thay đổi thuộc TT 77 Điều 3 và Điều 10 (Điều 12 khoản 2–3 của TT 77 dẫn chiếu
tới chúng). Đặt tên thay vì chép khối ba dòng vào từng bản ghi: chép tay là chỗ sinh lỗi, mà sai
mốc hiệu lực thì mọi hạn trong phiếu tác động đều sai theo.
"""


def _hieu_luc(gia_tri: Any, mo_ta: str) -> Any:
    if isinstance(gia_tri, str):
        if gia_tri not in MOC_HIEU_LUC:
            hop_le = ", ".join(sorted(MOC_HIEU_LUC))
            raise ValueError(f"{mo_ta}: mốc hiệu lực {gia_tri!r} không có; tên hợp lệ: {hop_le}")
        return MOC_HIEU_LUC[gia_tri]
    return gia_tri


def doc_yaml_changes(path: str | Path) -> list[ChangeRecord]:
    """Nạp file YAML nhãn tầng 1, điền `defaults` và khai triển tên mốc hiệu lực.

    Lỗi luôn kèm `change_id` và số thứ tự bản ghi: vết lỗi Pydantic trần không chỉ ra được bản
    ghi nào trong file hơn hai chục bản ghi.
    """
    path = Path(path)
    du_lieu = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    mac_dinh = du_lieu.get("defaults") or {}

    ket_qua: list[ChangeRecord] = []
    for thu_tu, tho in enumerate(du_lieu.get("changes") or [], start=1):
        mo_ta = f"{path.name} bản ghi #{thu_tu} ({tho.get('change_id', 'chưa có change_id')})"
        ban_ghi: dict[str, Any] = {**mac_dinh, **tho}
        ban_ghi["effective"] = _hieu_luc(ban_ghi.get("effective"), mo_ta)
        if isinstance(ban_ghi.get("new_text"), str):
            # Block scalar YAML `|` giữ lại dấu xuống dòng cuối; nó không thuộc điều khoản.
            ban_ghi["new_text"] = ban_ghi["new_text"].strip("\n")
        try:
            ket_qua.append(ChangeRecord.model_validate(ban_ghi))
        except ValidationError as e:
            raise ValueError(f"{mo_ta}: {e}") from e

    da_thay: set[str] = set()
    for c in ket_qua:
        if c.change_id in da_thay:
            raise ValueError(f"{path.name}: change_id {c.change_id!r} xuất hiện nhiều lần")
        da_thay.add(c.change_id)

    return ket_qua


def doi_chieu_new_text(changes: list[ChangeRecord], van_ban_nguon: str) -> list[str]:
    """Kiểm `new_text` của từng bản ghi có thật sự xuất hiện trong văn bản sửa đổi không.

    Node 5 đo độ chính xác trích dẫn **so với nhãn gold**; nếu chính nhãn gold chép sai một chữ
    thì con số đó không nói lên điều gì. Phép kiểm bỏ qua khác biệt về khoảng trắng, hoa thường
    và vị trí dấu thanh, vì người gán nhãn chép từ bản `.txt` đã bị ngắt dòng.

    Trả về danh sách mô tả lỗi; rỗng nghĩa là mọi trích dẫn khớp.
    """
    khoa_nguon = khoa_so_khop(van_ban_nguon)
    return [
        f"{c.change_id}: new_text không khớp nguyên văn văn bản nguồn — "
        f"kiểm lại ranh giới cặp nháy cong quanh {c.new_text[:40]!r}…"
        for c in changes
        if c.new_text is not None and khoa_so_khop(c.new_text) not in khoa_nguon
    ]
