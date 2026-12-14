"""Tra xem một đơn vị đã có sẵn trong TT 50 chưa, để chọn `modify` hay `add`.

    uv run python scripts/tra_tt50.py                      # cây cấu trúc toàn văn bản
    uv run python scripts/tra_tt50.py "Điều 8"             # nội dung Điều 8 và các khoản của nó
    uv run python scripts/tra_tt50.py "Điều 8" "Khoản 5"   # nội dung đúng khoản đó

Có công cụ này để người gán nhãn không phải mở song song hai văn bản. Toàn bộ việc đọc nằm ở
TT 77; TT 50 chỉ cần tra đúng một câu hỏi — **chỗ này đã có sẵn chưa** — và đó là câu quyết định
giữa `modify` và `add`.
"""

import argparse
import sys
from collections import defaultdict
from pathlib import Path

from regchange.dataio import nap_units
from regchange.schemas import UnitLevel
from regchange.units import unit_path

DON_VI = Path("data/processed/legal/50_2024_TT-NHNN.units.jsonl")
VAN_BAN = "50/2024/TT-NHNN"


def in_cay(units) -> None:
    """Cây gọn: mỗi Điều một dòng, kèm số khoản và các điểm của từng khoản."""
    diem_cua_khoan: dict[tuple[str, str], list[str]] = defaultdict(list)
    khoan_cua_dieu: dict[str, list[str]] = defaultdict(list)
    tieu_de: dict[str, str] = {}

    for u in units:
        if u.level is UnitLevel.ARTICLE:
            dong_dau = (u.text or "").split("\n")[0]
            tieu_de[u.article] = dong_dau[:60]
        elif u.level is UnitLevel.CLAUSE:
            khoan_cua_dieu[u.article].append(u.clause)
        elif u.level is UnitLevel.POINT:
            diem_cua_khoan[(u.article, u.clause)].append(u.point)

    for dieu, ten in tieu_de.items():
        khoan = khoan_cua_dieu.get(dieu, [])
        print(f"\n{dieu} — {ten}" if ten else f"\n{dieu}")
        for k in khoan:
            diem = diem_cua_khoan.get((dieu, k), [])
            hau_to = f"  ({', '.join(diem)})" if diem else ""
            print(f"    {k}{hau_to}")

    phu_luc = [u.article for u in units if u.level is UnitLevel.APPENDIX]
    if phu_luc:
        print(f"\nPhụ lục: {', '.join(phu_luc)}")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("dieu", nargs="?", help='vd. "Điều 8" hoặc "Phụ lục số 01"')
    p.add_argument("khoan", nargs="?", help='vd. "Khoản 5"')
    p.add_argument("diem", nargs="?", help='vd. "Điểm a"')
    args = p.parse_args()

    if not DON_VI.exists():
        raise SystemExit(f"Thiếu {DON_VI}\n  → chạy: uv run python scripts/ingest_documents.py")
    units = nap_units(DON_VI)

    if not args.dieu:
        in_cay(units)
        print(f'\n{len(units)} đơn vị. Tra một chỗ cụ thể: tra_tt50.py "Điều 8" "Khoản 5"')
        return

    try:
        duong_dan = unit_path(VAN_BAN, args.dieu, args.khoan, args.diem)
    except ValueError as e:
        raise SystemExit(f'{e}\n  → viết đúng dạng: "Điều 8" "Khoản 5" "Điểm a"') from e

    bang = {u.unit_path: u for u in units}
    u = bang.get(duong_dan)
    vi_tri = " ".join(x for x in (args.dieu, args.khoan, args.diem) if x)

    if u is None:
        print(f"{vi_tri}: KHÔNG có trong TT 50  →  change_type: add")
        cung_cap = sorted(k for k in bang if k.rsplit("/", 1)[0] == duong_dan.rsplit("/", 1)[0])
        if cung_cap:
            print(f"\nCùng cấp đang có: {', '.join(k.rsplit('/', 1)[1] for k in cung_cap)}")
        return

    print(f"{vi_tri}: ĐÃ CÓ trong TT 50  →  change_type: modify")
    print(f"\n{u.text}")

    con = sorted(k for k in bang if k.startswith(duong_dan + "/"))
    if con:
        print(f"\nBên dưới có: {', '.join(k.rsplit('/', 1)[1] for k in con)}")


if __name__ == "__main__":
    main()
