"""Chuẩn hóa văn bản tiếng Việt để so khớp chuỗi.

Tách riêng khỏi Node 5 vì cả khâu kiểm chứng trích dẫn lẫn khâu đối chiếu nguyên văn khi gán
nhãn đều cần, mà khâu gán nhãn không nên kéo theo cả tầng gọi LLM.
"""

import re
import unicodedata

_TONES = {"̀", "́", "̃", "̉", "̣"}
_VOWELS = set("aeiouyAEIOUY")
_SPACES = re.compile(r"\s+")


def chuan_hoa_dau(text: str) -> str:
    """Đưa dấu thanh về vị trí cố định trong cụm nguyên âm, giữ nguyên thanh điệu.

    Tiếng Việt có hai quy ước đặt dấu: "hòa" (dấu trên nguyên âm chính) và "hoà" (dấu trên
    nguyên âm cuối). NFC không gộp được hai cách viết này vì chúng là hai chuỗi ký tự khác nhau,
    nên so khớp chuỗi sẽ trượt oan. Hàm này dời mọi dấu thanh về **nguyên âm đầu của cụm**.

    Kết quả là **khóa so sánh**, không phải văn bản để hiển thị: với cụm ba nguyên âm nó có thể
    tạo ra chuỗi không đúng chính tả ("ược" → "ựơc"), nhưng hai cách viết của cùng một từ luôn
    cho cùng một khóa, và thanh điệu vẫn được giữ nên "mà" không lẫn với "má".
    """
    nfd = unicodedata.normalize("NFD", text)
    out: list[str] = []
    cum: list[list] = []  # [ký tự gốc, các dấu không phải thanh]
    thanh: str | None = None

    def xa():
        nonlocal cum, thanh
        for i, (goc, dau) in enumerate(cum):
            out.append(goc)
            out.extend(dau)
            if i == 0 and thanh:
                out.append(thanh)
        cum, thanh = [], None

    for ch in nfd:
        if unicodedata.combining(ch):
            if ch in _TONES:
                thanh = ch
            elif cum:
                cum[-1][1].append(ch)
            else:
                out.append(ch)
        elif ch in _VOWELS:
            cum.append([ch, []])
        else:
            xa()
            out.append(ch)
    xa()
    return unicodedata.normalize("NFC", "".join(out))


def khoa_so_khop(text: str) -> str:
    """Khóa so khớp: gộp khoảng trắng, bỏ phân biệt hoa thường, chuẩn hóa vị trí dấu thanh."""
    return chuan_hoa_dau(_SPACES.sub(" ", text).strip().lower())
