"""Kho phiên bản văn bản: tra nội dung một đơn vị tại một ngày, theo đối tượng áp dụng.

Đây là thành phần trả lời câu hỏi mà RAG thường trả lời sai: "khoản 5 Điều 8 **đang có hiệu lực**
nói gì?" — câu trả lời phụ thuộc ngày hỏi, và với TT 77/2025 còn phụ thuộc đối tượng áp dụng.

**Hợp đồng với Node 2 (Consolidation).** Khi một thay đổi có mốc hiệu lực riêng cho một nhóm đối
tượng, Node 2 phải sinh **dòng thời gian đầy đủ cho nhóm đó**, không chỉ sinh phiên bản mới:

    phiên bản 1, "all",            01/01/2025 → 01/03/2026
    phiên bản 2, "all",            01/03/2026 →
    phiên bản 1, "chỉ tổ chức",    01/01/2025 → 01/10/2026     ← bắt buộc phải có
    phiên bản 2, "chỉ tổ chức",    01/10/2026 →

Thiếu dòng "phiên bản 1 cho nhóm đối tượng", tra ngày 01/05/2026 cho nhóm đó sẽ không có kết quả,
hoặc tệ hơn là rơi về lịch chung và trả nội dung mới trong khi nhóm đó còn 5 tháng nữa mới áp dụng.
"""

from collections import defaultdict
from collections.abc import Iterable
from datetime import date

from regchange.schemas import LegalUnitVersion

ALL = "all"


class VersionStore:
    def __init__(self, units: Iterable[LegalUnitVersion]) -> None:
        self._by_key: dict[tuple[str, str], list[LegalUnitVersion]] = defaultdict(list)
        for u in units:
            self._by_key[(u.unit_path, u.applicable_subject)].append(u)

    def unit_at(self, unit_path: str, on_date: date, subject: str = ALL) -> LegalUnitVersion | None:
        """Phiên bản có hiệu lực tại `on_date`, hoặc None nếu đơn vị chưa tồn tại tại ngày đó.

        Lịch riêng của `subject` che hoàn toàn lịch chung: chỉ khi đối tượng không có dòng thời
        gian riêng cho đơn vị này thì mới dùng lịch `all`.
        """
        candidates = self._by_key.get((unit_path, subject), [])
        if not candidates and subject != ALL:
            candidates = self._by_key.get((unit_path, ALL), [])

        effective = [
            u
            for u in candidates
            if u.effective_from <= on_date and (u.effective_to is None or on_date < u.effective_to)
        ]
        if not effective:
            return None
        return max(effective, key=lambda u: (u.effective_from, u.version))

    def document_at(
        self, document: str, on_date: date, subject: str = ALL
    ) -> list[LegalUnitVersion]:
        """Toàn bộ đơn vị của một văn bản đang có hiệu lực tại `on_date`, theo thứ tự `unit_path`."""
        paths = {path for path, _ in self._by_key if path.startswith(f"{document}/")}
        units = (self.unit_at(path, on_date, subject) for path in sorted(paths))
        return [u for u in units if u is not None]
