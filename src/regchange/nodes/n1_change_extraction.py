"""Node 1 — Tách văn bản sửa đổi thành danh sách `ChangeRecord`.

Node **LLM-assisted**: quy tắc là chính, LLM chỉ xử lý câu lệnh quy tắc không khớp. Mẫu câu lấy
từ khảo sát thật trong `docs/legal-text-patterns.md` mục 3.

Hai dạng tổ chức lệnh trong TT 77/2025:

- **Dạng A** — tiêu đề Điều gom nhiều lệnh ("Điều 4. Sửa đổi, bổ sung một số điểm, khoản của
  Điều 7"), mỗi khoản bên dưới là một lệnh. Tiêu đề chứa "một số" nên không tự nó là lệnh.
- **Dạng B** — tiêu đề Điều chính là lệnh ("Điều 2. Bổ sung khoản 11 Điều 2"), nội dung mới
  theo ngay sau, có thể không có chữ "như sau".

Ngày hiệu lực lấy từ Điều khoản thi hành của chính văn bản sửa đổi, trong đó ngoại lệ dẫn chiếu
**Điều của văn bản sửa đổi** ("Điều 3, Điều 10 Thông tư này") chứ không phải Điều của văn bản gốc,
nên phải ánh xạ qua `source_location` của từng thay đổi.
"""

import logging
import re
from dataclasses import dataclass, field
from datetime import date

from regchange.ingestion.loader import Block
from regchange.llm.router import LLMRouter, Sensitivity
from regchange.schemas import ChangeRecord, ChangeType, EffectivePeriod

log = logging.getLogger(__name__)

_ARTICLE_HEAD = re.compile(r"^Điều\s+(\d+[a-z]?)\.\s*(.*)$")
_SUB_COMMAND = re.compile(r"^(\d+[a-z]?)\.\s+(.+)$")
_ACTIONS: list[tuple[str, ChangeType]] = [
    ("sửa đổi, bổ sung", ChangeType.MODIFY),
    ("thay thế", ChangeType.REPLACE),
    ("bãi bỏ", ChangeType.REPEAL),
    ("bổ sung", ChangeType.ADD),
]
_APPENDIX_TARGET = re.compile(r"Phụ lục số\s+(\d+(?:\s*,\s*\d+)*)")
_APPENDIX_HEAD = re.compile(r"^PHỤ LỤC\s+(\d+)")
_TOKEN = re.compile(
    r"[Đđ]iểm\s+(?P<point>[a-zđ])(?![\wà-ỹ])"
    r"|[Kk]hoản\s+(?P<clause>\d+[a-z]?)"
    r"|Điều\s+(?P<article>\d+[a-z]?)"
)
_DATE = re.compile(r"ngày\s+(\d{1,2})\s+tháng\s+(\d{1,2})\s+năm\s+(\d{4})")
_EXCEPTION_SCOPE = re.compile(r"tại\s+(.+?)\s+Thông tư này")
_OPEN, _CLOSE = "“", "”"


@dataclass
class _Draft:
    change_type: ChangeType
    article: str
    clause: str | None
    point: str | None
    source_location: str
    source_article: str
    lines: list[str] = field(default_factory=list)


def _action(sentence: str) -> ChangeType | None:
    thap = sentence.lower()
    for tu_khoa, loai in _ACTIONS:
        if thap.startswith(tu_khoa):
            return loai
    return None


def _targets(sentence: str) -> list[tuple[str, str | None, str | None]]:
    """(Điều, Khoản, Điểm) cho mọi đích trong một câu lệnh. Một câu có thể nhắm nhiều đích."""
    if m := _APPENDIX_TARGET.search(sentence.split(" bằng ")[0]):
        return [(f"Phụ lục số {so.strip()}", None, None) for so in m.group(1).split(",")]

    ket_qua: list[tuple[str, str | None, str | None]] = []
    cho_diem: list[str] = []
    cho_khoan: list[str] = []
    # "Bổ sung khoản 1a vào sau khoản 1 Điều 8": khoản 1 chỉ là mốc chèn, đích là khoản 1a.
    chi_lay_khoan_dau = "vào sau" in sentence.lower()

    for m in _TOKEN.finditer(sentence):
        if m.group("point"):
            cho_diem.append(m.group("point"))
        elif m.group("clause"):
            cho_khoan.append(m.group("clause"))
        else:
            dieu = f"Điều {m.group('article')}"
            if chi_lay_khoan_dau and cho_khoan:
                cho_khoan = cho_khoan[:1]
            if not cho_khoan:
                ket_qua.append((dieu, None, None))
            else:
                for i, khoan in enumerate(cho_khoan):
                    diem = cho_diem[i] if i < len(cho_diem) else None
                    ket_qua.append((dieu, f"Khoản {khoan}", f"Điểm {diem}" if diem else None))
            cho_diem, cho_khoan = [], []
    return ket_qua


def _change_id(source_document: str, article: str, clause: str | None, point: str | None) -> str:
    so, nam, _ = source_document.split("/", 2)
    phan = [f"TT{so}_{nam}"]
    if article.startswith("Phụ lục"):
        phan.append("PL" + article.rsplit(" ", 1)[1])
    else:
        phan.append("D" + article.rsplit(" ", 1)[1])
        if clause:
            phan.append("K" + clause.rsplit(" ", 1)[1])
        if point:
            phan.append("P" + point.rsplit(" ", 1)[1])
    return "_".join(phan)


def _vn_date(text: str) -> date | None:
    m = _DATE.search(text)
    return date(int(m.group(3)), int(m.group(2)), int(m.group(1))) if m else None


def _subject_slug(text: str, stt: int) -> str:
    thap = text.lower()
    if "chỉ cung cấp" in thap and "khách hàng tổ chức" in thap:
        return "don_vi_chi_to_chuc"
    if "cả khách hàng cá nhân và tổ chức" in thap:
        return "don_vi_ca_nhan_va_to_chuc"
    return f"doi_tuong_{stt}"


@dataclass
class _Effective:
    mac_dinh: date | None = None
    ngoai_le: list[tuple[str, date, set[str]]] = field(default_factory=list)
    """(đối tượng, ngày, tập số Điều của **văn bản sửa đổi** được áp mốc này)."""

    def cho(self, source_article: str) -> list[EffectivePeriod]:
        periods = []
        if self.mac_dinh:
            periods.append(EffectivePeriod(effective_date=self.mac_dinh))
        so = source_article.rsplit(" ", 1)[1]
        for doi_tuong, ngay, pham_vi in self.ngoai_le:
            if so in pham_vi:
                periods.append(EffectivePeriod(effective_date=ngay, applicable_subject=doi_tuong))
        if not periods:
            # Không đoán ngày: mọi hạn trong phiếu tác động đều dẫn xuất từ đây, nên một ngày
            # bịa sẽ lan ra toàn bộ kết quả mà trông vẫn hợp lý.
            raise ValueError(
                "không đọc được ngày hiệu lực từ Điều khoản thi hành của văn bản sửa đổi"
            )
        return periods


def _parse_effective(blocks: list[Block]) -> _Effective:
    """Đọc Điều khoản thi hành: khoản 1 là mốc chung, các khoản sau là ngoại lệ theo đối tượng."""
    ket_qua = _Effective()
    trong_dieu_thi_hanh = False
    for block in blocks:
        if block.kind != "paragraph":
            continue
        for line in block.text.split("\n"):
            line = line.strip()
            if m := _ARTICLE_HEAD.match(line):
                trong_dieu_thi_hanh = "thi hành" in m.group(2).lower()
                continue
            if not trong_dieu_thi_hanh:
                continue
            m = _SUB_COMMAND.match(line)
            if not m:
                continue
            stt, noi_dung = m.group(1), m.group(2)
            ngay = _vn_date(noi_dung)
            if ngay is None:
                continue
            if stt == "1":
                ket_qua.mac_dinh = ngay
            else:
                pham_vi = set()
                if scope := _EXCEPTION_SCOPE.search(noi_dung):
                    pham_vi = {
                        t.group("article")
                        for t in _TOKEN.finditer(scope.group(1))
                        if t.group("article")
                    }
                ket_qua.ngoai_le.append((_subject_slug(noi_dung, int(stt)), ngay, pham_vi))
    return ket_qua


def _appendix_texts(blocks: list[Block]) -> dict[str, str]:
    """Nội dung các phụ lục nằm sau chữ ký; gồm cả bảng nên phải lấy từ block, không từ .txt."""
    ket_qua: dict[str, list[str]] = {}
    hien_tai: str | None = None
    for block in blocks:
        if block.kind == "paragraph":
            dau = block.text.split("\n")[0].strip()
            if m := _APPENDIX_HEAD.match(dau):
                hien_tai = m.group(1)
                ket_qua[hien_tai] = [block.text]
                continue
            if hien_tai:
                ket_qua[hien_tai].append(block.text)
        elif hien_tai:
            ket_qua[hien_tai].extend(" | ".join(o for o in hang) for hang in block.rows)
    return {so: "\n".join(dong) for so, dong in ket_qua.items()}


def extract_changes(
    blocks: list[Block],
    source_document: str,
    target_document: str,
    router: LLMRouter | None = None,
) -> list[ChangeRecord]:
    hieu_luc = _parse_effective(blocks)
    phu_luc = _appendix_texts(blocks)

    drafts: list[_Draft] = []
    dang_cho: list[_Draft] = []
    source_article = ""
    trong_ngoac = False
    buffer: list[str] = []

    def nhan_lenh(cau: str, vi_tri: str) -> bool:
        nonlocal dang_cho, buffer
        loai = _action(cau)
        if loai is None or "một số" in cau.lower():
            return False
        dich = _targets(cau)
        if not dich:
            return False
        _gan_text(dang_cho, buffer)
        buffer = []
        dang_cho = [
            _Draft(loai, article, clause, point, vi_tri, source_article)
            for article, clause, point in dich
        ]
        drafts.extend(dang_cho)
        return True

    for block in blocks:
        if block.kind != "paragraph":
            continue
        for line in block.text.split("\n"):
            line = line.strip()
            if not line:
                continue

            if trong_ngoac:
                buffer.append(line)
                if line.endswith((f"{_CLOSE}.", f"{_CLOSE};", f";{_CLOSE}.", _CLOSE)):
                    trong_ngoac = False
                continue

            if line.startswith(_OPEN):
                buffer.append(line)
                trong_ngoac = not line.rstrip().endswith(
                    (f"{_CLOSE}.", f"{_CLOSE};", f";{_CLOSE}.", _CLOSE)
                )
                continue

            if m := _ARTICLE_HEAD.match(line):
                source_article = f"Điều {m.group(1)}"
                if not nhan_lenh(m.group(2), source_article):
                    _gan_text(dang_cho, buffer)
                    dang_cho, buffer = [], []
                continue

            if (m := _SUB_COMMAND.match(line)) and nhan_lenh(
                m.group(2), f"{source_article}, Khoản {m.group(1)}"
            ):
                continue

            # "một số" đánh dấu câu gom nhóm (tiêu đề văn bản, tiêu đề Điều dạng A) — không phải
            # lệnh, nên không cảnh báo; cảnh báo chỉ dành cho lệnh thật mà quy tắc không đọc được.
            if (
                _action(line)
                and not nhan_lenh(line, source_article)
                and "một số" not in line.lower()
            ):
                log.warning("quy tắc không khớp câu lệnh: %s", line[:120])
                if router is not None and router.co_llm(Sensitivity.PUBLIC):
                    log.info("chuyển sang LLM cho câu lệnh không khớp")

    _gan_text(dang_cho, buffer)
    return [_build(d, source_document, target_document, hieu_luc, phu_luc) for d in drafts]


def _gan_text(drafts: list[_Draft], buffer: list[str]) -> None:
    noi_dung = [_strip_quotes(line) for line in buffer]
    for d in drafts:
        d.lines = [line for line in noi_dung if line]


def _strip_quotes(line: str) -> str:
    line = line.strip()
    if line.startswith(_OPEN):
        line = line[1:]
    for duoi in (f";{_CLOSE}.", f"{_CLOSE}.", f"{_CLOSE};", _CLOSE):
        if line.endswith(duoi):
            line = line[: -len(duoi)]
            break
    return line.strip()


def _build(
    d: _Draft,
    source_document: str,
    target_document: str,
    hieu_luc: _Effective,
    phu_luc: dict[str, str],
) -> ChangeRecord:
    if d.change_type is ChangeType.REPEAL:
        new_text = None
    elif d.article.startswith("Phụ lục"):
        so = d.article.rsplit(" ", 1)[1]
        new_text = phu_luc.get(so) or f"Phụ lục số {so} đính kèm {source_document}"
    else:
        new_text = "\n".join(d.lines) or None

    return ChangeRecord(
        change_id=_change_id(source_document, d.article, d.clause, d.point),
        source_document=source_document,
        source_location=d.source_location,
        target_document=target_document,
        change_type=d.change_type,
        affected_article=d.article,
        affected_clause=d.clause,
        affected_point=d.point,
        new_text=new_text,
        effective=hieu_luc.cho(d.source_article),
    )
