"""Chuẩn hóa mọi văn bản DOCX trong manifest: data/raw/legal → data/processed/legal.

Sinh ba file cho mỗi văn bản:
- `<doc_id>.blocks.jsonl` — khối đoạn/bảng theo đúng thứ tự, đã chuẩn hóa
- `<doc_id>.txt`          — văn bản thuần để đọc nhanh
- `<doc_id>.units.jsonl`  — đơn vị Điều/Khoản/Điểm có `unit_path`

`units.jsonl` mới là bản dùng để gán nhãn và cho Node 2, không phải `.txt`: số khoản của Điều 2
và Điều 11 TT 50/2024 do Word tự đánh số nên **không xuất hiện trong `.txt`**, chỉ được phục hồi
ở bước tách đơn vị.
"""

import json
from collections import Counter
from datetime import date
from pathlib import Path

from regchange.ingestion.loader import load_docx, write_processed
from regchange.ingestion.parser import parse_document

RAW = Path("data/raw/legal")
OUT = Path("data/processed/legal")


def main() -> None:
    for line in (RAW / "manifest.jsonl").read_text(encoding="utf-8").splitlines():
        doc = json.loads(line)
        src = next((f for f in doc["files"] if f["dinh_dang"] == "docx"), None)
        if src is None:
            print(f"bỏ qua {doc['doc_id']}: chưa có bản docx")
            continue

        blocks = load_docx(RAW / src["file"])
        write_processed(blocks, OUT, doc["doc_id"])

        units = parse_document(
            blocks,
            document=doc["so_hieu"],
            introduced_by=doc["so_hieu"],
            default_effective=date.fromisoformat(doc["ngay_hieu_luc"]),
        )
        path = OUT / f"{doc['doc_id']}.units.jsonl"
        with open(path, "w", encoding="utf-8") as f:
            f.writelines(
                json.dumps(u.model_dump(mode="json"), ensure_ascii=False) + "\n" for u in units
            )

        n_tables = sum(b.kind == "table" for b in blocks)
        dem = Counter(u.level.value for u in units)
        print(
            f"{doc['doc_id']}: {len(blocks) - n_tables} đoạn, {n_tables} bảng → {len(units)} đơn vị "
            f"({dem['article']} Điều, {dem['clause']} Khoản, {dem['point']} Điểm, "
            f"{dem['appendix']} Phụ lục)"
        )


if __name__ == "__main__":
    main()
