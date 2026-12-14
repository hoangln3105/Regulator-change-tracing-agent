"""Chạy một sự kiện sửa đổi qua một cấu hình, ghi kết quả vào experiments/runs/.

    uv run python scripts/run_event.py --config m2
    uv run python scripts/run_event.py --config m2 --changes node1   # dùng Node 1 thay nhãn gold

Mặc định `--changes gold`: lấy thay đổi từ nhãn gán tay. Đó là cách cô lập lỗi — chạy Node 3–5
trên đầu vào đúng, để biết lỗi phía sau là của chính chúng chứ không phải lan từ Node 1. Chạy
thêm `--changes node1` rồi so hai kết quả chính là số liệu cho phân tích lỗi lan truyền.
"""

import argparse
import json
from datetime import UTC, date, datetime
from pathlib import Path

from regchange.app.render import render_phieu
from regchange.baselines.b0_single_rag import run_b0
from regchange.config import get_settings
from regchange.dataio import ghi_jsonl, nap_changes, nap_processes, nap_units
from regchange.ingestion.loader import load_docx
from regchange.llm.router import LLMRouter
from regchange.nodes.n1_change_extraction import extract_changes
from regchange.retrieval.bm25 import BM25Index
from regchange.workflow.graph import build_pipeline
from regchange.workflow.state import PipelineConfig

GOC = Path("data/processed/legal/50_2024_TT-NHNN.units.jsonl")
SUA_DOI = Path("data/raw/legal/77_2025_TT-NHNN.docx")
NHAN_GOLD = Path("data/golden/dev/tt77_changes.jsonl")
QUY_TRINH = Path("data/processes")
RUNS = Path("experiments/runs")

DOC_GOC = "50/2024/TT-NHNN"
DOC_SUA = "77/2025/TT-NHNN"


def _thieu(path: Path, goi_y: str) -> None:
    raise SystemExit(f"Thiếu {path}\n  → {goi_y}")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config", choices=["b0", "m1", "m2"], default="m2")
    p.add_argument("--changes", choices=["gold", "node1"], default="gold")
    p.add_argument("--date", default="2026-06-01", help="ngày tra hiệu lực khi kiểm chứng")
    p.add_argument("-k", type=int, default=5, help="số quy trình Node 3 giữ lại")
    args = p.parse_args()

    if not GOC.exists():
        _thieu(GOC, "chạy: uv run python scripts/ingest_documents.py")
    if not QUY_TRINH.is_dir() or not nap_processes(QUY_TRINH):
        _thieu(QUY_TRINH, "chưa có quy trình mô phỏng nào (đầu việc F trong kế hoạch)")

    units = nap_units(GOC)
    processes = nap_processes(QUY_TRINH)

    if args.changes == "gold":
        if not NHAN_GOLD.exists():
            _thieu(NHAN_GOLD, "chưa gán nhãn thay đổi (đầu việc E); hoặc dùng --changes node1")
        changes = nap_changes(NHAN_GOLD)
    else:
        if not SUA_DOI.exists():
            _thieu(SUA_DOI, "chưa có bản DOCX của văn bản sửa đổi")
        changes = extract_changes(load_docx(SUA_DOI), DOC_SUA, DOC_GOC)

    settings = get_settings()
    router = LLMRouter.from_settings(settings)
    index = BM25Index(processes)
    on_date = date.fromisoformat(args.date)

    print(
        f"cấu hình={args.config} nguồn_thay_đổi={args.changes} "
        f"thay_đổi={len(changes)} quy_trình={len(processes)} k={args.k}"
    )

    bat_dau = datetime.now(UTC).astimezone()
    if args.config == "b0":
        impacts = [r for c in changes for r in run_b0(c, index, router, k=args.k)]
    else:
        config = PipelineConfig(on_date=on_date, k=args.k, enable_verification=args.config == "m2")
        ket_qua = build_pipeline(index, router, config).invoke(
            {
                "units": units,
                "changes": changes,
                "source_document": DOC_SUA,
                "target_document": DOC_GOC,
            }
        )
        impacts = ket_qua["impacts"]
    giay = (datetime.now(UTC).astimezone() - bat_dau).total_seconds()

    thu_muc = RUNS / f"{args.config}-{args.changes}-{bat_dau:%Y%m%d-%H%M%S}"
    thu_muc.mkdir(parents=True, exist_ok=True)
    ghi_jsonl(thu_muc / "impacts.jsonl", impacts)
    (thu_muc / "phieu.html").write_text(
        render_phieu(impacts, tieu_de=f"{DOC_SUA} sửa đổi {DOC_GOC}"), encoding="utf-8"
    )
    meta = {
        "config": args.config,
        "nguon_thay_doi": args.changes,
        "so_thay_doi": len(changes),
        "so_quy_trinh": len(processes),
        "k": args.k,
        "ngay_tra_hieu_luc": args.date,
        "so_dong_phieu": len(impacts),
        "so_dong_da_kiem_chung": sum(1 for r in impacts if r.is_ready_for_review),
        "giay": round(giay, 2),
        "llm_calls": router.usage.calls,
        "input_tokens": router.usage.input_tokens,
        "output_tokens": router.usage.output_tokens,
    }
    (thu_muc / "meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print(json.dumps(meta, ensure_ascii=False, indent=2))
    print(f"→ {thu_muc}")


if __name__ == "__main__":
    main()
