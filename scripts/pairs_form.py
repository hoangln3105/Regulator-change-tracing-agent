"""Gán nhãn tầng 2 bằng cách điền bảng, thay cho hỏi–đáp trên terminal.

    uv run python scripts/pairs_form.py --xuat    # tạo bảng trống + bản tra cứu
    uv run python scripts/pairs_form.py --nhap    # đọc bảng đã điền -> pairs.jsonl

Vì sao có đường này bên cạnh `label_pairs.py`: phần lớn trong 80 cặp là `none` theo thiết kế,
và trả lời 80 lượt hỏi–đáp cho việc đó chậm hơn điền một cột trong bảng. Đổi lại, bảng không
chặn được lỗi ngay lúc gõ, nên `--nhap` kiểm tra lại toàn bộ trước khi ghi: sai một dòng là
không ghi dòng nào.

`--xuat` **không ghi đè** bảng đã có, để không xóa mất công điền dở.
"""

import argparse
import csv
import sys
from datetime import UTC, datetime
from pathlib import Path

from regchange.dataio import nap_processes, noi_jsonl
from regchange.golden import doc_yaml_changes
from regchange.labeling import dong_form_thanh_pair, muc_hop_le
from regchange.schemas import ChangeRecord, ImpactLevel, InternalProcess

COT = ["change_id", "process_id", "quy_trinh", "muc_do", "buoc", "ly_do"]


def nap_da_chon(duong_dan: Path, changes: list[ChangeRecord]) -> list[ChangeRecord]:
    ids = [
        d.strip()
        for d in duong_dan.read_text(encoding="utf-8").splitlines()
        if d.strip() and not d.lstrip().startswith("#")
    ]
    theo_id = {c.change_id: c for c in changes}
    thieu = [i for i in ids if i not in theo_id]
    if thieu:
        raise SystemExit(f"change_id không có trong file nhãn tầng 1: {thieu}")
    return [theo_id[i] for i in ids]


def viet_bang(csv_path: Path, changes: list[ChangeRecord], processes: list[InternalProcess]) -> int:
    with csv_path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COT)
        w.writeheader()
        for c in changes:
            for p in processes:
                w.writerow(
                    {
                        "change_id": c.change_id,
                        "process_id": p.process_id,
                        "quy_trinh": p.title,
                        "muc_do": "",
                        "buoc": "",
                        "ly_do": "",
                    }
                )
    return len(changes) * len(processes)


def viet_ban_tra_cuu(
    md_path: Path, changes: list[ChangeRecord], processes: list[InternalProcess]
) -> None:
    d = ["# Bản tra cứu để điền `pairs_form.csv`\n"]
    d.append(
        "Đọc một điều khoản ở Phần A, rồi duyệt 10 quy trình ở Phần B và điền 10 dòng tương "
        "ứng trong bảng. Cột `muc_do`: **1** = must_change, **2** = review, **3** = none.\n"
    )
    d.append("\n## Phần A — Nội dung mới của 8 thay đổi\n")
    for i, c in enumerate(changes, 1):
        dich = " ".join(x for x in [c.affected_article, c.affected_clause, c.affected_point] if x)
        moc = ", ".join(f"{m.effective_date} ({m.applicable_subject})" for m in c.effective)
        d.append(f"\n### A{i}. `{c.change_id}`\n")
        d.append(f"- Đích trong TT 50: **{dich}** — loại `{c.change_type.value}`")
        d.append(f"- Lệnh tại TT 77: {c.source_location}")
        d.append(f"- Hiệu lực: {moc}\n")
        d.append("> " + (c.new_text or "*(bãi bỏ, không có nội dung mới)*").replace("\n", "\n> "))
        d.append("")
    d.append("\n## Phần B — 10 quy trình nội bộ\n")
    for p in processes:
        d.append(f"\n### `{p.process_id}` — {p.title}\n")
        d.append(f"- Bộ phận: {', '.join(p.departments)}")
        d.append(f"- Phạm vi: {p.scope}")
        d.append(f"- Căn cứ: {', '.join(p.legal_basis) if p.legal_basis else '*(không có)*'}\n")
        for s in p.steps:
            d.append(f"- **{s.step_id}.** {s.text}")
        d.append("")
    md_path.write_text("\n".join(d) + "\n", encoding="utf-8")


def doc_bang(csv_path: Path, changes: list[ChangeRecord], processes: list[InternalProcess]):
    hop_le_change = {c.change_id for c in changes}
    hop_le_process = {p.process_id for p in processes}
    buoc_cua = {p.process_id: muc_hop_le(p) for p in processes}
    ngay = datetime.now(UTC).astimezone().date()

    nhan, loi, da_thay = [], [], set()
    with csv_path.open(encoding="utf-8-sig", newline="") as f:
        for so_dong, dong in enumerate(csv.DictReader(f), start=2):
            try:
                n = dong_form_thanh_pair(dong, so_dong=so_dong, ngay=ngay)
            except ValueError as e:
                loi.append(str(e))
                continue
            if n is None:
                continue
            if n.change_id not in hop_le_change:
                loi.append(f"dòng {so_dong}: change_id {n.change_id!r} không nằm trong 8 đã chọn")
                continue
            if n.process_id not in hop_le_process:
                loi.append(f"dòng {so_dong}: process_id {n.process_id!r} không có trong quy trình")
                continue
            la = [b for b in n.affected_section if b not in buoc_cua[n.process_id]]
            if la:
                loi.append(
                    f"dòng {so_dong}: {n.process_id} không có {la} — "
                    f"giá trị hợp lệ: {sorted(buoc_cua[n.process_id])}"
                )
                continue
            if n.cap in da_thay:
                loi.append(f"dòng {so_dong}: cặp {n.cap} bị điền hai lần")
                continue
            da_thay.add(n.cap)
            nhan.append(n)
    return nhan, loi


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--xuat", action="store_true", help="tạo bảng trống và bản tra cứu")
    g.add_argument("--nhap", action="store_true", help="đọc bảng đã điền, ghi pairs.jsonl")
    ap.add_argument("--yaml", type=Path, default=Path("data/golden/dev/tt77_changes.yaml"))
    ap.add_argument("--changes", type=Path, default=Path("data/golden/dev/selected_changes.txt"))
    ap.add_argument("--processes", type=Path, default=Path("data/processes"))
    ap.add_argument("--csv", type=Path, default=Path("data/golden/dev/pairs_form.csv"))
    ap.add_argument("--ref", type=Path, default=Path("data/golden/dev/pairs_form_doc.md"))
    ap.add_argument("--ra", type=Path, default=Path("data/golden/dev/pairs.jsonl"))
    a = ap.parse_args()

    changes = nap_da_chon(a.changes, doc_yaml_changes(a.yaml))
    processes = sorted(nap_processes(a.processes), key=lambda p: p.process_id)

    if a.xuat:
        if a.csv.exists():
            print(f"{a.csv} đã có — không ghi đè. Xóa tay nếu thật sự muốn làm lại từ đầu.")
            return 1
        so = viet_bang(a.csv, changes, processes)
        viet_ban_tra_cuu(a.ref, changes, processes)
        print(f"{so} dòng → {a.csv}")
        print(f"bản tra cứu  → {a.ref}")
        print("\nĐiền cột `muc_do`: 1 = must_change, 2 = review, 3 = none.")
        print("  must_change  → phải điền thêm cột `buoc` (vd. 2 hoặc 2,4) và cột `ly_do`")
        print("  review       → phải điền cột `ly_do`")
        print("  none         → để trống `buoc` và `ly_do`, script tự điền lý do")
        print(f"\nĐiền xong chạy: uv run python {Path(__file__).as_posix()} --nhap")
        return 0

    nhan, loi = doc_bang(a.csv, changes, processes)
    if loi:
        print(f"{len(loi)} lỗi — chưa ghi nhãn nào:\n", file=sys.stderr)
        for m in loi:
            print(f"  - {m}", file=sys.stderr)
        return 1

    a.ra.parent.mkdir(parents=True, exist_ok=True)
    a.ra.write_text("", encoding="utf-8")
    noi_jsonl(a.ra, nhan)

    tong = len(changes) * len(processes)
    dem = {m: sum(1 for n in nhan if n.impact_level is m) for m in ImpactLevel}
    print(f"{len(nhan)}/{tong} cặp đã gán → {a.ra}")
    print("  " + ", ".join(f"{m.value}={dem[m]}" for m in ImpactLevel))
    if len(nhan) < tong:
        print(f"  còn {tong - len(nhan)} dòng chưa điền `muc_do`")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
