"""Đọc văn bản DOCX thành chuỗi khối (đoạn văn / bảng) theo đúng thứ tự, đã chuẩn hóa.

Bảng được giữ nguyên dạng hàng × ô vì phụ lục (vd. Phụ lục 01 TT 77/2025) chứa nội dung quy định
trong bảng; phần đầu văn bản (cơ quan, số hiệu, ngày) và phần nơi nhận/chữ ký cũng nằm trong bảng.
"""

import json
import re
import unicodedata
from dataclasses import asdict, dataclass, field
from pathlib import Path

import docx
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.paragraph import Paragraph

_SPACES = re.compile("[ \t\u00a0\u2000-\u200b\u202f\u3000]+")


def normalize(text: str) -> str:
    """NFC, gộp khoảng trắng, giữ xuống dòng mềm (vd. "PHỤ LỤC 01\\nPHÂN LOẠI...")."""
    text = unicodedata.normalize("NFC", text)
    lines = (_SPACES.sub(" ", line).strip() for line in text.splitlines())
    return "\n".join(line for line in lines if line)


@dataclass
class Block:
    index: int
    kind: str  # "paragraph" | "table"
    text: str = ""
    rows: list[list[str]] = field(default_factory=list)
    num_level: int | None = None
    """Cấp danh sách tự đánh số của Word (0 = ngoài cùng), None nếu đoạn không đánh số tự động.

    Bắt buộc phải giữ: khoản của Điều 2 và Điều 11 TT 50/2024 là danh sách Word, số "1.", "2."
    nằm trong định nghĩa đánh số chứ không nằm trong `paragraph.text`. Không có trường này thì
    parser mất toàn bộ số khoản của hai Điều đó — trong đó Điều 11 là đích TT 77/2025 sửa.
    """
    num_id: int | None = None
    """Danh sách Word mà đoạn thuộc về (`w:numId`).

    Cần cùng với `num_level` vì Word có thể đặt hai danh sách khác cấp pháp lý ở cùng `ilvl 0`:
    trong Điều 11 TT 50/2024, `numId` 14 là danh sách khoản còn `numId` 15 là danh sách điểm của
    khoản 3 (SMS OTP, Voice OTP…). Chỉ xét `ilvl` sẽ đếm điểm thành khoản và làm lệch số khoản.
    """


def _numbering(p: Paragraph) -> tuple[int | None, int | None]:
    """(cấp danh sách, id danh sách) của đoạn, hoặc (None, None) nếu không đánh số tự động."""
    pr = p._p.find(qn("w:pPr"))
    if pr is None:
        return None, None
    num_pr = pr.find(qn("w:numPr"))
    if num_pr is None:
        return None, None
    ilvl = num_pr.find(qn("w:ilvl"))
    num_id = num_pr.find(qn("w:numId"))
    return (
        int(ilvl.get(qn("w:val"))) if ilvl is not None else 0,
        int(num_id.get(qn("w:val"))) if num_id is not None else None,
    )


def _table_rows(table: Table) -> list[list[str]]:
    rows = []
    for row in table.rows:
        cells, prev = [], None
        for cell in row.cells:
            # Ô gộp (merged) được python-docx trả lại nhiều lần cùng một đối tượng.
            if cell._tc is prev:
                continue
            prev = cell._tc
            cells.append(normalize(cell.text))
        rows.append(cells)
    return rows


def load_docx(path: str | Path) -> list[Block]:
    d = docx.Document(str(path))
    blocks: list[Block] = []
    for el in d.element.body.iterchildren():
        tag = el.tag.rsplit("}", 1)[-1]
        if tag == "p":
            p = Paragraph(el, d)
            text = normalize(p.text)
            if text:
                level, num_id = _numbering(p)
                blocks.append(
                    Block(len(blocks), "paragraph", text=text, num_level=level, num_id=num_id)
                )
        elif tag == "tbl":
            rows = _table_rows(Table(el, d))
            if any(any(c for c in r) for r in rows):
                blocks.append(Block(len(blocks), "table", rows=rows))
    return blocks


def to_plain_text(blocks: list[Block]) -> str:
    out = []
    for b in blocks:
        if b.kind == "paragraph":
            out.append(b.text)
        else:
            out.extend(" | ".join(c.replace("\n", " / ") for c in r) for r in b.rows)
    return "\n".join(out) + "\n"


def write_processed(blocks: list[Block], out_dir: str | Path, doc_id: str) -> None:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / f"{doc_id}.blocks.jsonl", "w", encoding="utf-8") as f:
        f.writelines(json.dumps(asdict(b), ensure_ascii=False) + "\n" for b in blocks)
    (out_dir / f"{doc_id}.txt").write_text(to_plain_text(blocks), encoding="utf-8")
