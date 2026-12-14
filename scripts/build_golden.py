"""Dịch nhãn tầng 1 từ YAML sang JSONL, có đối chiếu nguyên văn với văn bản nguồn.

    uv run python scripts/build_golden.py           # kiểm tra rồi ghi JSONL
    uv run python scripts/build_golden.py --check   # chỉ kiểm tra, không ghi

Gán nhãn vào `data/golden/dev/tt77_changes.yaml`, không sửa tay file `.jsonl`: file JSONL là
**kết quả dịch**, chạy lại script là ghi đè.
"""

import argparse
import sys
from collections import Counter
from pathlib import Path

from regchange.dataio import ghi_jsonl
from regchange.golden import doc_yaml_changes, doi_chieu_new_text

NGUON = Path("data/golden/dev/tt77_changes.yaml")
DICH = Path("data/golden/dev/tt77_changes.jsonl")
VAN_BAN = Path("data/processed/legal/77_2025_TT-NHNN.txt")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check", action="store_true", help="chỉ kiểm tra, không ghi JSONL")
    p.add_argument("--yaml", type=Path, default=NGUON)
    p.add_argument("--out", type=Path, default=DICH)
    args = p.parse_args()

    if not args.yaml.exists():
        raise SystemExit(
            f"Thiếu {args.yaml}\n"
            f"  → chép mẫu: docs/templates/tt77_changes.yaml, rồi gán nhãn theo "
            f"docs/annotation-guideline.md"
        )

    try:
        changes = doc_yaml_changes(args.yaml)
    except ValueError as e:
        raise SystemExit(f"Nhãn không hợp lệ:\n  {e}") from e

    if not VAN_BAN.exists():
        raise SystemExit(f"Thiếu {VAN_BAN}\n  → chạy: uv run python scripts/ingest_documents.py")

    loi = doi_chieu_new_text(changes, VAN_BAN.read_text(encoding="utf-8"))
    if loi:
        print(f"{len(loi)} bản ghi có new_text không khớp văn bản nguồn:", file=sys.stderr)
        for dong in loi:
            print(f"  - {dong}", file=sys.stderr)
        raise SystemExit(1)

    theo_loai = Counter(c.change_type.value for c in changes)
    theo_moc = Counter(len(c.effective) for c in changes)
    print(f"{len(changes)} thay đổi, mọi new_text khớp nguyên văn {VAN_BAN.name}")
    print("  theo loại:", ", ".join(f"{k}={v}" for k, v in sorted(theo_loai.items())))
    print("  số mốc hiệu lực:", ", ".join(f"{k} mốc={v}" for k, v in sorted(theo_moc.items())))

    if args.check:
        return
    ghi_jsonl(args.out, changes)
    print(f"→ {args.out}")


if __name__ == "__main__":
    main()
