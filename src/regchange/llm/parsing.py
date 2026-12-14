"""Đọc JSON từ đầu ra LLM một cách chịu lỗi.

Mô hình hay bọc JSON trong rào ```json hoặc kèm một câu dẫn. Đây là lỗi định dạng, không phải lỗi
nội dung, nên xử lý ở đây thay vì để từng node tự chống đỡ.
"""

import json
import logging
import re

log = logging.getLogger(__name__)

_RAO = re.compile(r"^\s*```(?:json)?\s*|\s*```\s*$", re.IGNORECASE)


def doc_json(text: str) -> dict | None:
    """Trả về object JSON đầu tiên trong `text`, hoặc None nếu không có JSON hợp lệ."""
    sach = _RAO.sub("", text.strip())
    dau, cuoi = sach.find("{"), sach.rfind("}")
    if dau == -1 or cuoi <= dau:
        log.warning("đầu ra LLM không chứa JSON: %s", text[:120])
        return None
    try:
        ket_qua = json.loads(sach[dau : cuoi + 1])
    except json.JSONDecodeError as e:
        log.warning("JSON từ LLM không hợp lệ (%s): %s", e, text[:120])
        return None
    return ket_qua if isinstance(ket_qua, dict) else None
