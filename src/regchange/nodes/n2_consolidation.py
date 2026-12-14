"""Node 2 — Hợp nhất: áp các thay đổi vào văn bản gốc và gắn ngày hiệu lực theo từng đơn vị.

Node xác định, không dùng LLM: cùng đầu vào luôn cho cùng kết quả. Lý do là Node 5 so khớp trích
dẫn với kết quả của node này, và kiểm toán phải đối chiếu lại được từng bước.

Đầu ra là **toàn bộ** các phiên bản (cũ lẫn mới) để nạp thẳng vào `VersionStore`. Khi một thay
đổi có mốc hiệu lực riêng cho một nhóm đối tượng, node sinh thêm một dòng thời gian đầy đủ cho
nhóm đó — xem hợp đồng mô tả trong `regchange.storage.versioning`.
"""

from datetime import date

from regchange.schemas import ChangeRecord, ChangeType, LegalUnitVersion, UnitLevel
from regchange.units import unit_path

ALL = "all"


def _level(change: ChangeRecord) -> UnitLevel:
    if change.affected_point:
        return UnitLevel.POINT
    if change.affected_clause:
        return UnitLevel.CLAUSE
    if change.affected_article.strip().startswith("Phụ lục"):
        return UnitLevel.APPENDIX
    return UnitLevel.ARTICLE


def _phien_ban_moi(
    path: str,
    change: ChangeRecord,
    text: str | None,
    version: int,
    effective_from: date,
    subject: str,
) -> LegalUnitVersion:
    return LegalUnitVersion(
        unit_path=path,
        document=change.target_document,
        level=_level(change),
        article=change.affected_article,
        clause=change.affected_clause,
        point=change.affected_point,
        text=text,
        version=version,
        effective_from=effective_from,
        applicable_subject=subject,
        introduced_by=change.source_document,
    )


def consolidate(
    units: list[LegalUnitVersion], changes: list[ChangeRecord]
) -> list[LegalUnitVersion]:
    out = list(units)

    for change in changes:
        path = unit_path(
            change.target_document,
            change.affected_article,
            change.affected_clause,
            change.affected_point,
        )
        # Dòng thời gian chung trước khi áp thay đổi này.
        truoc = sorted(
            (u for u in out if u.unit_path == path and u.applicable_subject == ALL),
            key=lambda u: (u.effective_from, u.version),
        )
        if change.change_type is not ChangeType.ADD and not truoc:
            raise ValueError(f"không tìm thấy đơn vị {path} để áp thay đổi {change.change_id}")

        version = max((u.version for u in truoc), default=0) + 1
        text = None if change.change_type is ChangeType.REPEAL else change.new_text

        for period in change.effective:
            subject = period.applicable_subject
            if subject == ALL:
                if truoc:
                    latest = truoc[-1]
                    i = next(i for i, u in enumerate(out) if u is latest)
                    out[i] = latest.model_copy(update={"effective_to": period.effective_date})
            else:
                # Nhóm đối tượng có lịch riêng cần dòng thời gian đầy đủ của chính nó, không chỉ
                # phiên bản mới — nếu không, tra ngày trước mốc riêng sẽ rơi về lịch chung và
                # trả nội dung mới trong khi nhóm này còn chưa phải áp dụng.
                for i, u in enumerate(truoc):
                    cuoi = i == len(truoc) - 1
                    out.append(
                        u.model_copy(
                            update={
                                "applicable_subject": subject,
                                "effective_to": period.effective_date if cuoi else u.effective_to,
                            }
                        )
                    )
            out.append(_phien_ban_moi(path, change, text, version, period.effective_date, subject))

    return out
