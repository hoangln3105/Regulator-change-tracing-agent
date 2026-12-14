"""Công cụ gán nhãn tầng 2: mức ảnh hưởng của từng cặp (điều khoản × quy trình).

    uv run python scripts/label_pairs.py                  # gán tiếp lần đầu
    uv run python scripts/label_pairs.py --gan-lai 30     # gán lại sau ~2 tuần (đo kappa)

Mỗi nhãn được ghi **ngay** xuống file, nên dừng lúc nào cũng được và chạy lại là gán tiếp từ cặp
dang dở. Ở chế độ gán lại, công cụ **không bao giờ hiện nhãn cũ**: thấy nhãn cũ thì con số đồng
thuận không còn ý nghĩa.
"""

import argparse
import sys
from datetime import UTC, datetime
from pathlib import Path

from pydantic import ValidationError

from regchange.dataio import nap_changes, nap_pairs, nap_processes, noi_jsonl
from regchange.labeling import cap_can_gan, chon_mau_gan_lai
from regchange.schemas import ChangeRecord, ImpactLevel, InternalProcess, PairLabel

CHANGES = Path("data/golden/dev/tt77_changes.jsonl")
PROCESSES = Path("data/processes")
PAIRS = Path("data/golden/dev/pairs.jsonl")
PAIRS_LAN_HAI = Path("data/golden/dev/pairs_round2.jsonl")
DA_CHON = Path("data/golden/dev/selected_changes.txt")

NGANG = "─" * 78
DAM = "═" * 78
MUC = {"1": ImpactLevel.MUST_CHANGE, "2": ImpactLevel.REVIEW, "3": ImpactLevel.NONE}


class Thoat(Exception):
    """Người dùng gõ q, hoặc stdin hết dữ liệu."""


def hoi(nhac: str) -> str:
    try:
        return input(nhac).strip()
    except EOFError as e:
        raise Thoat from e


def in_thay_doi(c: ChangeRecord) -> None:
    vi_tri = " ".join(p for p in (c.affected_article, c.affected_clause, c.affected_point) if p)
    moc = ", ".join(f"{p.effective_date} ({p.applicable_subject})" for p in c.effective)
    print(f"\n{NGANG}\nĐIỀU KHOẢN — {vi_tri}  [{c.change_type.value}]  hiệu lực {moc}\n{NGANG}")
    print(c.new_text or "(điều khoản bị bãi bỏ)")


def in_quy_trinh(p: InternalProcess) -> None:
    print(f"\n{NGANG}\nQUY TRÌNH {p.process_id} — {p.title}\n{NGANG}")
    print(f"Bộ phận: {', '.join(p.departments)}")
    print(f"Mục đích: {p.purpose}")
    print(f"Phạm vi: {p.scope}")
    if p.legal_basis:
        print(f"Căn cứ: {', '.join(p.legal_basis)}")
    print()
    for i, buoc in enumerate(p.steps, start=1):
        print(f"  [{i}] {buoc.step_id}: {buoc.text}")


def hoi_cac_buoc(process: InternalProcess) -> list[str] | None:
    """Trả về danh sách step_id, hoặc None khi người gán không chỉ ra được bước nào."""
    while True:
        tra_loi = hoi("Bước nào bị ảnh hưởng? (số, cách nhau bằng dấu phẩy; Enter = không rõ) > ")
        if not tra_loi:
            return None
        try:
            so = [int(x) for x in tra_loi.replace(" ", "").split(",") if x]
        except ValueError:
            print("  ! chỉ nhập số thứ tự của bước")
            continue
        if any(not 1 <= n <= len(process.steps) for n in so):
            print(f"  ! số bước phải trong khoảng 1–{len(process.steps)}")
            continue
        return [process.steps[n - 1].step_id for n in so]


def gan_mot_cap(c: ChangeRecord, p: InternalProcess, vong: int) -> PairLabel | None:
    """Hỏi cho đến khi ra một nhãn hợp lệ. Trả None nếu người dùng chọn để sau."""
    while True:
        print(f"\n{NGANG}")
        print("Có phải sửa chữ trong file quy trình này không?")
        print("  [1] must_change   [2] review   [3] none   [s] để sau   [x] xem lại   [q] thoát")
        chon = hoi("> ").lower()

        if chon == "q":
            raise Thoat
        if chon == "s":
            return None
        if chon == "x":
            in_thay_doi(c)
            in_quy_trinh(p)
            continue
        if chon not in MUC:
            print("  ! gõ 1, 2, 3, s, x hoặc q")
            continue

        muc = MUC[chon]
        cac_buoc: list[str] = []
        if muc is not ImpactLevel.NONE:
            tim_duoc = hoi_cac_buoc(p)
            if tim_duoc is None and muc is ImpactLevel.MUST_CHANGE:
                print(
                    "  ! must_change phải chỉ ra bước cụ thể. Không chỉ ra được thì theo hướng "
                    "dẫn phải hạ xuống review."
                )
                if hoi("  Hạ xuống review? [y/N] > ").lower() != "y":
                    continue
                muc = ImpactLevel.REVIEW
            else:
                cac_buoc = tim_duoc or []

        ly_do = hoi("Căn cứ (một câu, nêu bước/khoản cụ thể) > ")
        try:
            return PairLabel(
                change_id=c.change_id,
                process_id=p.process_id,
                impact_level=muc,
                affected_section=cac_buoc,
                reason=ly_do,
                annotated_on=datetime.now(UTC).astimezone().date(),
                round=vong,
            )
        except ValidationError as e:
            print(f"  ! nhãn không hợp lệ: {e.errors()[0]['msg']}")


def chay(
    cap: list[tuple[str, str]],
    bang_change: dict[str, ChangeRecord],
    bang_process: dict[str, InternalProcess],
    ra: Path,
    vong: int,
) -> int:
    dem = 0
    change_truoc: str | None = None
    try:
        for thu_tu, (cid, pid) in enumerate(cap, start=1):
            c, p = bang_change[cid], bang_process[pid]
            print(f"\n\n{DAM}\n[{thu_tu}/{len(cap)}]  {cid}  ×  {pid}\n{DAM}")
            if cid != change_truoc:
                in_thay_doi(c)
                change_truoc = cid
            else:
                vi_tri = " ".join(
                    x for x in (c.affected_article, c.affected_clause, c.affected_point) if x
                )
                print(f"(vẫn điều khoản {vi_tri} — gõ x để xem lại nội dung)")
            in_quy_trinh(p)

            nhan = gan_mot_cap(c, p, vong)
            if nhan is None:
                continue
            noi_jsonl(ra, [nhan])
            dem += 1
    except (Thoat, KeyboardInterrupt):
        print("\n\nDừng theo yêu cầu.")
    return dem


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--gan-lai", type=int, metavar="N", help="gán lại N cặp để đo kappa (vòng 2)")
    p.add_argument("--seed", type=int, default=20261219, help="seed chọn mẫu gán lại")
    p.add_argument("--changes", help="danh sách change_id, cách nhau bằng dấu phẩy")
    args = p.parse_args()

    if not CHANGES.exists():
        raise SystemExit(
            f"Thiếu {CHANGES}\n  → gán nhãn tầng 1 rồi chạy: uv run python scripts/build_golden.py"
        )
    processes = nap_processes(PROCESSES)
    if not processes:
        raise SystemExit(f"Chưa có quy trình nào trong {PROCESSES} (đầu việc F trong kế hoạch)")

    changes = nap_changes(CHANGES)
    bang_change = {c.change_id: c for c in changes}
    bang_process = {q.process_id: q for q in processes}

    if args.gan_lai:
        da_gan = nap_pairs(PAIRS)
        if not da_gan:
            raise SystemExit(f"Chưa có nhãn vòng 1 trong {PAIRS}")
        xong_vong_hai = {n.cap for n in nap_pairs(PAIRS_LAN_HAI)}
        mau = [n for n in chon_mau_gan_lai(da_gan, args.gan_lai, args.seed)]
        cap = [n.cap for n in mau if n.cap not in xong_vong_hai]
        print(
            f"Gán lại {len(cap)} cặp (mẫu {len(mau)}, seed {args.seed}). "
            f"Nhãn cũ không được hiển thị — đó là điều kiện để kappa có nghĩa."
        )
        so = chay(cap, bang_change, bang_process, PAIRS_LAN_HAI, vong=2)
        print(f"\nĐã ghi {so} nhãn vòng 2 vào {PAIRS_LAN_HAI}")
        print("So hai vòng: uv run python scripts/agreement.py")
        return

    chon = _loc_thay_doi(args.changes, changes)
    da_gan = nap_pairs(PAIRS)
    cap = cap_can_gan(chon, processes, da_gan)
    tong = len(chon) * len(processes)
    print(
        f"{len(chon)} thay đổi × {len(processes)} quy trình = {tong} cặp; "
        f"đã gán {tong - len(cap)}, còn {len(cap)}."
    )
    if not cap:
        print("Xong hết. Kiểm tra: uv run pytest tests/test_golden.py -v")
        return

    so = chay(cap, bang_change, bang_process, PAIRS, vong=1)
    print(f"\nĐã ghi {so} nhãn vào {PAIRS}. Còn {len(cap) - so} cặp.")
    print("Kiểm tra rồi commit: uv run pytest tests/test_golden.py -v")


def _loc_thay_doi(tham_so: str | None, changes: list[ChangeRecord]) -> list[ChangeRecord]:
    """Chọn các thay đổi cần gán. Hướng dẫn yêu cầu 8 thay đổi đại diện, không gán cả 21."""
    if tham_so:
        muon = [x.strip() for x in tham_so.split(",") if x.strip()]
    elif DA_CHON.exists():
        muon = [
            d.strip()
            for d in DA_CHON.read_text(encoding="utf-8").splitlines()
            if d.strip() and not d.lstrip().startswith("#")
        ]
    else:
        raise SystemExit(
            f"Chưa chọn thay đổi nào để gán.\n"
            f"  → ghi 8 change_id vào {DA_CHON} (mỗi dòng một id, tiêu chí chọn ở "
            f"docs/annotation-guideline.md mục 'Chọn 8 thay đổi đại diện')\n"
            f"  → hoặc chạy với --changes id1,id2,..."
        )

    bang = {c.change_id: c for c in changes}
    thieu = [m for m in muon if m not in bang]
    if thieu:
        raise SystemExit(f"change_id không có trong {CHANGES}: {', '.join(thieu)}")
    return [bang[m] for m in muon]


if __name__ == "__main__":
    main()
