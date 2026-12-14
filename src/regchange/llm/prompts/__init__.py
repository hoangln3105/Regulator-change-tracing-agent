"""Nạp prompt từ file .txt cạnh module này.

Prompt để ngoài mã nguồn vì chúng là đối tượng được chỉnh trong thực nghiệm: mỗi lần sửa prompt
là một cấu hình khác, và báo cáo phải trích được nguyên văn bản prompt đã dùng.
"""

from functools import lru_cache
from pathlib import Path

_THU_MUC = Path(__file__).parent


@lru_cache
def nap(ten: str) -> str:
    return (_THU_MUC / f"{ten}.txt").read_text(encoding="utf-8")


def dung(ten: str, **truong: str) -> str:
    return nap(ten).format(**truong)
