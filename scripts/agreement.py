"""So lần gán đầu với lần gán lại, in Cohen's kappa và danh sách cặp bất đồng.

    uv run python scripts/agreement.py

Số kappa này đi thẳng vào báo cáo: nó là bằng chứng duy nhất về chất lượng bộ nhãn khi chỉ có
một người gán. Danh sách bất đồng quan trọng không kém — mỗi cặp bất đồng là một chỗ hướng dẫn
gán nhãn chưa đủ rõ, và nên được nhắc trong phần bàn luận.
"""

import sys
from pathlib import Path

from regchange.dataio import nap_pairs
from regchange.evaluation.agreement import do_dong_thuan

VONG1 = Path("data/golden/dev/pairs.jsonl")
VONG2 = Path("data/golden/dev/pairs_round2.jsonl")

# Landis & Koch (1977), mốc diễn giải hay được trích trong các bài về gán nhãn.
DIEN_GIAI = [
    (0.81, "gần như hoàn toàn (almost perfect)"),
    (0.61, "đáng kể (substantial)"),
    (0.41, "trung bình (moderate)"),
    (0.21, "vừa phải (fair)"),
    (0.00, "yếu (slight)"),
]


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    for path in (VONG1, VONG2):
        if not path.exists():
            raise SystemExit(
                f"Thiếu {path}\n  → gán lại trước: uv run python scripts/label_pairs.py --gan-lai 30"
            )

    kq = do_dong_thuan(nap_pairs(VONG1), nap_pairs(VONG2))
    muc = next((ten for nguong, ten in DIEN_GIAI if kq.kappa >= nguong), "bất đồng hệ thống")

    print(f"Cohen's kappa = {kq.kappa:.3f} — {muc}")
    print(f"Tỷ lệ trùng thô = {kq.ty_le_trung:.1%} trên {kq.so_cap} cặp")

    if not kq.bat_dong:
        print("\nKhông có cặp nào bất đồng.")
        return

    print(f"\n{len(kq.bat_dong)} cặp bất đồng — đọc lại để xem hướng dẫn thiếu gì:")
    for cid, pid, a, b in kq.bat_dong:
        print(f"  {cid} × {pid}: vòng 1 = {a.value}, vòng 2 = {b.value}")


if __name__ == "__main__":
    main()
