"""Địa chỉ đơn vị pháp lý — nơi duy nhất định nghĩa dạng `unit_path`.

`50/2024/TT-NHNN/D8/K5` = khoản 5 Điều 8 của Thông tư 50/2024/TT-NHNN.
Phụ lục nằm ở cấp văn bản: `50/2024/TT-NHNN/PL01`.

Parser (tách văn bản gốc) và Node 2 (hợp nhất thay đổi) phải sinh ra cùng một chuỗi cho cùng một
đơn vị, nếu không Node 2 sẽ không tìm thấy đích để áp thay đổi. Vì vậy cả hai dùng chung hàm này.
"""

import re

_ARTICLE = re.compile(r"^Điều\s+(\S+)$")
_CLAUSE = re.compile(r"^Khoản\s+(\S+)$")
_POINT = re.compile(r"^Điểm\s+(\S+)$")
_APPENDIX = re.compile(r"^Phụ lục(?:\s+số)?\s+(\S+)$")


def _part(pattern: re.Pattern[str], value: str, prefix: str) -> str:
    m = pattern.match(value.strip())
    if m is None:
        raise ValueError(f"không đọc được đơn vị {value!r}")
    return prefix + m.group(1)


def unit_path(
    document: str, article: str, clause: str | None = None, point: str | None = None
) -> str:
    """Dựng địa chỉ từ nhãn tiếng Việt, vd. ("Điều 8", "Khoản 5") → `<doc>/D8/K5`."""
    article = article.strip()
    if _APPENDIX.match(article):
        return f"{document}/{_part(_APPENDIX, article, 'PL')}"

    path = f"{document}/{_part(_ARTICLE, article, 'D')}"
    if clause:
        path += f"/{_part(_CLAUSE, clause, 'K')}"
        if point:
            path += f"/{_part(_POINT, point, 'P')}"
    elif point:
        raise ValueError("có điểm thì phải có khoản")
    return path
