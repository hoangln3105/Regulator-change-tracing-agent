"""Chạy ba cấu hình B0 / M1 / M2 trên cùng dữ liệu và in bảng so sánh.

    uv run python scripts/run_ablation.py

Ba cấu hình dùng **cùng tập thay đổi, cùng kho quy trình, cùng mô hình** — chỉ khác kiến trúc:

- **B0** một lần truy xuất + một lần gọi LLM cho mỗi thay đổi, không kiểm chứng.
- **M1** đủ 5 node, tắt Node 5.
- **M2** đủ 5 node.

M1 và M2 chỉ khác một cờ, nên chênh lệch giữa chúng đo đúng phần đóng góp của Node 5. Chênh lệch
giữa B0 và M2 đo phần đóng góp của cả kiến trúc.

Nếu có `data/golden/dev/pairs.jsonl`, script tính thêm recall quy trình bị ảnh hưởng.
"""

import json
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

RUNS = Path("experiments/runs")
PAIRS = Path("data/golden/dev/pairs.jsonl")
CAU_HINH = ["b0", "m1", "m2"]


def _recall_quy_trinh(impacts: list[dict]) -> float | None:
    """Recall các cặp (thay đổi × quy trình) có ảnh hưởng thật, nếu đã có nhãn cặp."""
    if not PAIRS.exists():
        return None
    gold = set()
    for line in PAIRS.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        d = json.loads(line)
        if d.get("impact_level") in ("must_change", "review"):
            gold.add((d["change_id"], d["process_id"]))
    if not gold:
        return None
    tim_duoc = {(r["change_id"], r["process_id"]) for r in impacts}
    return len(gold & tim_duoc) / len(gold)


def main() -> None:
    ket_qua = []
    for cau_hinh in CAU_HINH:
        print(f"\n=== {cau_hinh.upper()} ===", flush=True)
        truoc = set(RUNS.glob("*")) if RUNS.exists() else set()
        xong = subprocess.run(
            [sys.executable, "scripts/run_event.py", "--config", cau_hinh], check=False
        )
        if xong.returncode != 0:
            raise SystemExit(f"cấu hình {cau_hinh} chạy lỗi, dừng ablation")

        moi = sorted(set(RUNS.glob("*")) - truoc)
        if not moi:
            raise SystemExit(f"không tìm thấy thư mục kết quả của {cau_hinh}")
        thu_muc = moi[-1]
        meta = json.loads((thu_muc / "meta.json").read_text(encoding="utf-8"))
        impacts = [
            json.loads(line)
            for line in (thu_muc / "impacts.jsonl").read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        meta["recall_quy_trinh"] = _recall_quy_trinh(impacts)
        meta["thu_muc"] = str(thu_muc)
        ket_qua.append(meta)

    cot = [
        ("Cấu hình", lambda m: m["config"].upper()),
        ("Dòng phiếu", lambda m: m["so_dong_phieu"]),
        ("Đã kiểm chứng", lambda m: m["so_dong_da_kiem_chung"]),
        (
            "Recall quy trình",
            lambda m: "—" if m["recall_quy_trinh"] is None else f"{m['recall_quy_trinh']:.2f}",
        ),
        ("Lượt gọi LLM", lambda m: m["llm_calls"]),
        ("Token vào", lambda m: m["input_tokens"]),
        ("Token ra", lambda m: m["output_tokens"]),
        ("Giây", lambda m: m["giay"]),
    ]
    dong = [
        "| " + " | ".join(ten for ten, _ in cot) + " |",
        "|" + "|".join("---" for _ in cot) + "|",
    ]
    for m in ket_qua:
        dong.append("| " + " | ".join(str(lay(m)) for _, lay in cot) + " |")
    bang = "\n".join(dong)

    out = RUNS / f"ablation-{datetime.now(UTC).astimezone():%Y%m%d-%H%M%S}"
    out.mkdir(parents=True, exist_ok=True)
    (out / "ket_qua.json").write_text(
        json.dumps(ket_qua, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (out / "bang.md").write_text(bang + "\n", encoding="utf-8")

    print("\n" + bang)
    print(f"\n→ {out}")
    if ket_qua[0]["recall_quy_trinh"] is None:
        print("\nChưa có data/golden/dev/pairs.jsonl nên chưa tính được recall quy trình.")


if __name__ == "__main__":
    main()
