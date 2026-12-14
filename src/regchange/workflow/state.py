"""Trạng thái và cấu hình của workflow."""

import operator
from dataclasses import dataclass
from datetime import date
from typing import Annotated, TypedDict

from regchange.ingestion.loader import Block
from regchange.schemas import ChangeRecord, ImpactRecord, LegalUnitVersion
from regchange.storage.versioning import ALL, VersionStore


@dataclass(frozen=True)
class PipelineConfig:
    on_date: date
    """Ngày dùng để tra nội dung điều khoản đang có hiệu lực khi kiểm chứng trích dẫn."""
    k: int = 5
    """Số quy trình Node 3 giữ lại cho mỗi thay đổi."""
    subject: str = ALL
    enable_verification: bool = True
    """False là cấu hình M1 — đủ 5 node nhưng bỏ bước kiểm chứng của Node 5."""


class WorkflowState(TypedDict, total=False):
    # Đầu vào
    blocks: list[Block]
    units: list[LegalUnitVersion]
    source_document: str
    target_document: str

    # Trung gian
    changes: list[ChangeRecord]
    consolidated: list[LegalUnitVersion]
    store: VersionStore

    raw_impacts: Annotated[list[ImpactRecord], operator.add]
    """Kết quả Node 4 gom từ các nhánh song song — mỗi nhánh một điều khoản."""

    impacts: list[ImpactRecord]
    """Phiếu tác động sau Node 5. Tách khỏi `raw_impacts` vì Node 5 **thay thế** danh sách chứ
    không cộng thêm, mà nhánh gom lại dùng phép cộng."""
