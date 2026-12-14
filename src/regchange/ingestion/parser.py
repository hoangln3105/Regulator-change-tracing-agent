"""Tách văn bản đã chuẩn hóa thành các đơn vị Điều / Khoản / Điểm.

Thứ bậc trong văn bản NHNN: Chương → Mục → Điều → Khoản → Điểm → Tiết. `UnitLevel` không có cấp
tiết, nên nội dung tiết ("(i)", "(ii)"…) được gộp vào text của điểm chứa nó. Chương/Mục chỉ là ngữ
cảnh, không sinh đơn vị.

`unit_path`: `<so_hieu>/D<điều>/K<khoản>/P<điểm>`, vd. `50/2024/TT-NHNN/D20/K1/Pb`.

**Hai cách đánh số cùng tồn tại trong một văn bản.** Phần lớn Điều của TT 50/2024 đánh số khoản
bằng chữ trong nội dung ("1. ", "2. "), nhưng Điều 2 và Điều 11 dùng danh sách tự đánh số của Word
— số nằm trong định nghĩa đánh số, không nằm trong text. Với các đoạn đó, số khoản/điểm được phục
hồi bằng cách đếm theo thứ tự xuất hiện **trong phạm vi một Điều**, đúng ngữ nghĩa pháp lý (khoản
đánh lại từ 1 ở mỗi Điều), chứ không đếm theo `numId` của Word — Điều 11 đổi `numId` giữa bài nên
đếm theo `numId` sẽ cho số khoản sai.
"""

import re
from dataclasses import dataclass, field
from datetime import date

from regchange.ingestion.loader import Block
from regchange.schemas import LegalUnitVersion, UnitLevel
from regchange.units import unit_path

# "Điều 8." / "Điều 8a." — số có thể mang hậu tố chữ khi được văn bản sửa đổi bổ sung.
_ARTICLE = re.compile(r"^Điều\s+(\d+[a-z]?)\.\s*(.*)$")
# "1. " / "1a. "
_CLAUSE = re.compile(r"^(\d+[a-z]?)\.\s+(.+)$")
# "a) " — chữ cái tiếng Việt, có đ, không có f j w z.
_POINT = re.compile(r"^([abcdđeghiklmnopqrstuvxy])\)\s+(.+)$")
# Ngữ cảnh, không sinh đơn vị. Buộc có số/số La Mã ngay sau để không khớp các từ thường bắt đầu
# bằng cùng chữ — "Phần mềm ứng dụng Mobile Banking..." là đoạn dẫn của Điều 8, không phải tiêu đề.
_CONTEXT = re.compile(r"^(Chương|Mục|Phần)\s+(?:[IVXLCDM]+|\d+|thứ)\b")
# Phụ lục nằm sau chữ ký. Từ đây trở đi ngừng tách Điều/Khoản: đánh số bên trong phụ lục là của
# bảng biểu, không phải của điều khoản. Mỗi phụ lục thành một đơn vị cấp APPENDIX.
_APPENDIX = re.compile(r"^PHỤ LỤC\s+(\d+)")

# Thứ tự chữ cái đánh điểm trong văn bản pháp luật Việt Nam: có đ sau d, không có f, j, w, z.
_POINT_LETTERS = [
    "a", "b", "c", "d", "đ", "e", "g", "h", "i", "k", "l", "m",
    "n", "o", "p", "q", "r", "s", "t", "u", "v", "x", "y",
]  # fmt: skip


@dataclass
class _Draft:
    level: UnitLevel
    article: str
    clause: str | None
    point: str | None
    path: str
    lines: list[str] = field(default_factory=list)


def _is_heading(line: str) -> bool:
    """Dòng toàn chữ in hoa là tiêu đề chương/mục/phụ lục bị xuống dòng mềm."""
    return not any(c.islower() for c in line)


def parse_document(
    blocks: list[Block],
    document: str,
    introduced_by: str,
    default_effective: date,
) -> list[LegalUnitVersion]:
    drafts: list[_Draft] = []
    current: _Draft | None = None
    art_num: str | None = None
    clause_num: str | None = None
    n_clause = 0  # số khoản đã gặp trong Điều hiện tại (để phục hồi danh sách tự đánh số)
    n_point = 0  # số điểm đã gặp trong khoản hiện tại
    clause_list_id: int | None = None  # w:numId của danh sách giữ vai trò khoản trong Điều này

    def open_draft(
        level: UnitLevel, clause: str | None, point: str | None, path: str, first: str
    ) -> _Draft:
        draft = _Draft(
            level=level,
            article=f"Điều {art_num}",
            clause=clause,
            point=point,
            path=path,
            lines=[first] if first else [],
        )
        drafts.append(draft)
        return draft

    def open_appendix(so: str, first: str) -> _Draft:
        draft = _Draft(
            level=UnitLevel.APPENDIX,
            article=f"Phụ lục số {so}",
            clause=None,
            point=None,
            path=unit_path(document, f"Phụ lục số {so}"),
            lines=[first],
        )
        drafts.append(draft)
        return draft

    phu_luc: str | None = None

    for block in blocks:
        if block.kind == "table":
            # Bảng chỉ giữ lại khi đang trong phụ lục: phần đầu văn bản và khối "Nơi nhận /
            # THỐNG ĐỐC" cũng là bảng nhưng không phải nội dung quy định.
            if phu_luc is not None and current is not None:
                current.lines.extend(" | ".join(o) for o in block.rows)
            continue
        if block.kind != "paragraph":
            continue
        lines = [line.strip() for line in block.text.split("\n")]
        lines = [line for line in lines if line]
        if not lines:
            continue

        if m := _APPENDIX.match(lines[0]):
            phu_luc = m.group(1)
            current = open_appendix(phu_luc, lines[0])
            current.lines.extend(lines[1:])
            continue
        if phu_luc is not None:
            if current is not None:
                current.lines.extend(lines)
            continue

        # Đoạn do Word tự đánh số: số khoản/điểm không có trong text, phục hồi theo thứ tự.
        if block.num_level is not None and art_num is not None:
            # Danh sách đầu tiên gặp trong Điều, khi còn chưa vào khoản nào, là danh sách khoản.
            # Mọi danh sách khác — kể cả cũng ở ilvl 0 nhưng khác numId — là danh sách điểm.
            if clause_list_id is None and clause_num is None:
                clause_list_id = block.num_id
            rest = lines
            if block.num_level == 0 and block.num_id == clause_list_id:
                n_clause += 1
                n_point = 0
                clause_num = str(n_clause)
                current = open_draft(
                    UnitLevel.CLAUSE,
                    f"Khoản {clause_num}",
                    None,
                    unit_path(document, f"Điều {art_num}", f"Khoản {clause_num}"),
                    lines[0],
                )
                rest = lines[1:]
            elif clause_num is not None and n_point < len(_POINT_LETTERS):
                n_point += 1
                letter = _POINT_LETTERS[n_point - 1]
                current = open_draft(
                    UnitLevel.POINT,
                    f"Khoản {clause_num}",
                    f"Điểm {letter}",
                    unit_path(document, f"Điều {art_num}", f"Khoản {clause_num}", f"Điểm {letter}"),
                    lines[0],
                )
                rest = lines[1:]
            if current is not None:
                current.lines.extend(rest)
            continue

        for line in lines:
            m = _ARTICLE.match(line)
            if m:
                art_num, clause_num = m.group(1), None
                n_clause = n_point = 0
                clause_list_id = None
                current = open_draft(
                    UnitLevel.ARTICLE,
                    None,
                    None,
                    unit_path(document, f"Điều {art_num}"),
                    m.group(2),
                )
                continue

            # Mọi thứ trước Điều đầu tiên là phần đầu văn bản (quốc hiệu, tên, "Căn cứ ...").
            if art_num is None:
                continue
            if _CONTEXT.match(line) or _is_heading(line):
                continue

            m = _CLAUSE.match(line)
            if m:
                clause_num = m.group(1)
                n_point = 0
                if clause_num.isdigit():
                    n_clause = int(clause_num)
                current = open_draft(
                    UnitLevel.CLAUSE,
                    f"Khoản {clause_num}",
                    None,
                    unit_path(document, f"Điều {art_num}", f"Khoản {clause_num}"),
                    m.group(2),
                )
                continue

            m = _POINT.match(line)
            if m and clause_num is not None:
                letter = m.group(1)
                n_point = _POINT_LETTERS.index(letter) + 1
                current = open_draft(
                    UnitLevel.POINT,
                    f"Khoản {clause_num}",
                    f"Điểm {letter}",
                    unit_path(document, f"Điều {art_num}", f"Khoản {clause_num}", f"Điểm {letter}"),
                    m.group(2),
                )
                continue

            # Tiết và dòng xuống dòng mềm: nối vào đơn vị đang mở.
            if current is not None:
                current.lines.append(line)

    return _build(drafts, document, introduced_by, default_effective)


def _build(
    drafts: list[_Draft],
    document: str,
    introduced_by: str,
    default_effective: date,
) -> list[LegalUnitVersion]:
    units = []
    for d in drafts:
        text = "\n".join(line for line in d.lines if line).strip()
        if not text:
            continue
        units.append(
            LegalUnitVersion(
                unit_path=d.path,
                document=document,
                level=d.level,
                article=d.article,
                clause=d.clause,
                point=d.point,
                text=text,
                version=1,
                effective_from=default_effective,
                introduced_by=introduced_by,
            )
        )
    return units
