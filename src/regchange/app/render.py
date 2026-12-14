"""Render phiếu tác động ra một trang HTML tĩnh, không phụ thuộc mạng.

Phạm vi cố ý hẹp: xem và chụp ảnh cho báo cáo. Không có backend, không có phê duyệt thật — việc
phê duyệt, nhật ký và phân quyền nằm ngoài phạm vi đã cắt của đồ án.

Nguyên tắc trình bày bám đúng thiết kế: **dòng chưa kiểm chứng không nằm lẫn trong phiếu chính
thức** mà tách xuống hàng chờ xử lý thủ công, để người duyệt không vô tình ký vào kết luận chưa
có căn cứ.
"""

from collections import defaultdict
from collections.abc import Iterable, Sequence
from datetime import UTC, date, datetime
from html import escape

from regchange.schemas import ImpactRecord, VerificationStatus

_NHAN_TRANG_THAI = {
    VerificationStatus.VERIFIED: ("đã kiểm chứng", "ok"),
    VerificationStatus.PENDING: ("chưa kiểm chứng", "cho"),
    VerificationStatus.UNVERIFIED: ("trích dẫn không khớp", "loi"),
    VerificationStatus.NEEDS_MANUAL: ("không kiểm được", "loi"),
}

_CSS = """
:root { --vien: #d8dee9; --mo: #5b6672; --ok: #1c7c4a; --loi: #a4342a; --cho: #8a6d1f; }
* { box-sizing: border-box; }
body { margin: 0; padding: 32px 16px; background: #f6f7f9; color: #1b1f24;
  font: 15px/1.6 -apple-system, "Segoe UI", system-ui, sans-serif; }
main { max-width: 1100px; margin: 0 auto; }
h1 { font-size: 22px; margin: 0 0 4px; }
.meta { color: var(--mo); font-size: 13px; margin-bottom: 24px; }
.tong { display: flex; flex-wrap: wrap; gap: 12px; margin-bottom: 28px; }
.o { background: #fff; border: 1px solid var(--vien); border-radius: 8px; padding: 12px 16px; }
.o b { display: block; font-size: 22px; }
.o span { color: var(--mo); font-size: 13px; }
h2 { font-size: 17px; margin: 32px 0 8px; }
h3 { font-size: 14px; margin: 20px 0 8px; color: var(--mo); text-transform: uppercase;
  letter-spacing: .04em; }
table { width: 100%; border-collapse: collapse; background: #fff; border: 1px solid var(--vien);
  border-radius: 8px; overflow: hidden; }
th, td { text-align: left; padding: 10px 12px; border-bottom: 1px solid var(--vien);
  vertical-align: top; font-size: 14px; }
th { background: #eef1f5; font-weight: 600; }
tr:last-child td { border-bottom: 0; }
blockquote { margin: 6px 0 0; padding-left: 10px; border-left: 3px solid var(--vien);
  color: var(--mo); font-size: 13px; }
.badge { display: inline-block; padding: 1px 8px; border-radius: 999px; font-size: 12px;
  border: 1px solid currentColor; white-space: nowrap; }
.ok { color: var(--ok); } .loi { color: var(--loi); } .cho { color: var(--cho); }
.trong { background: #fff; border: 1px dashed var(--vien); border-radius: 8px; padding: 24px;
  text-align: center; color: var(--mo); }
@media (max-width: 720px) { body { padding: 16px; } table, thead, tbody, tr, td, th
  { display: block; width: 100%; } th { display: none; }
  td { border-bottom: 0; } tr { border-bottom: 1px solid var(--vien); padding: 8px 0; } }
"""


def _ngay(d: date) -> str:
    return d.strftime("%d/%m/%Y")


def _trich_dan(record: ImpactRecord) -> str:
    return "".join(
        "<blockquote>{vi_tri}: “{quote}”</blockquote>".format(
            vi_tri=escape(" ".join(p for p in (c.article, c.clause, c.point) if p) or c.document),
            quote=escape(c.quote),
        )
        for c in record.citations
    )


def _bang(records: Sequence[ImpactRecord]) -> str:
    hang = []
    for r in records:
        nhan, lop = _NHAN_TRANG_THAI[r.verification_status]
        hang.append(
            "<tr>"
            f"<td><b>{escape(r.process_id)}</b><br>{escape(r.affected_section)}</td>"
            f"<td>{escape(r.gap_description)}{_trich_dan(r)}</td>"
            f"<td>{escape(r.recommended_action) or '—'}</td>"
            f"<td>{_ngay(r.deadline)}</td>"
            f'<td><span class="badge {lop}">{nhan}</span><br>'
            f"<small>độ tin cậy {r.confidence:.2f}</small></td>"
            "</tr>"
        )
    return (
        "<table><thead><tr>"
        "<th>Quy trình / Bước</th><th>Khoảng trống và căn cứ</th>"
        "<th>Đề xuất điều chỉnh</th><th>Hạn</th><th>Kiểm chứng</th>"
        "</tr></thead><tbody>" + "".join(hang) + "</tbody></table>"
    )


def _theo_bo_phan(records: Iterable[ImpactRecord]) -> str:
    nhom: dict[str, list[ImpactRecord]] = defaultdict(list)
    for r in records:
        for bo_phan in r.responsible_department:
            nhom[bo_phan].append(r)
    return "".join(f"<h3>{escape(bo_phan)}</h3>{_bang(nhom[bo_phan])}" for bo_phan in sorted(nhom))


def render_phieu(
    impacts: Sequence[ImpactRecord], tieu_de: str, ngay_lap: date | None = None
) -> str:
    chinh_thuc = [r for r in impacts if r.is_ready_for_review]
    thu_cong = [r for r in impacts if not r.is_ready_for_review]

    phan_chinh = (
        _theo_bo_phan(chinh_thuc)
        if chinh_thuc
        else '<p class="trong">Không có dòng nào đã kiểm chứng.</p>'
    )
    phan_thu_cong = (
        f"<h2>Cần người xử lý</h2>{_bang(thu_cong)}"
        if thu_cong
        else '<h2>Cần người xử lý</h2><p class="trong">Không có dòng nào phải xử lý thủ công.</p>'
    )

    ngay_lap = ngay_lap or datetime.now(UTC).astimezone().date()
    return f"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Phiếu tác động — {escape(tieu_de)}</title>
<style>{_CSS}</style></head><body><main>
<h1>Phiếu tác động — {escape(tieu_de)}</h1>
<p class="meta">Lập ngày {_ngay(ngay_lap)} · Bản đề xuất sơ bộ do hệ thống sinh,
cần người có thẩm quyền xem xét trước khi thực hiện.</p>
<div class="tong">
  <div class="o"><b>{len(impacts)}</b><span>tổng số dòng</span></div>
  <div class="o"><b>{len(chinh_thuc)}</b><span>đã kiểm chứng</span></div>
  <div class="o"><b>{len(thu_cong)}</b><span>cần người xử lý</span></div>
</div>
<h2>Phiếu tác động chính thức</h2>
{phan_chinh}
{phan_thu_cong}
</main></body></html>"""
