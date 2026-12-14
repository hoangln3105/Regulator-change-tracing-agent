"""Một dòng phiếu tác động: Node 3 chọn cặp, Node 4 phân tích, Node 5 kiểm chứng."""

from datetime import date
from enum import StrEnum

from pydantic import BaseModel, Field, model_validator


class ImpactLevel(StrEnum):
    MUST_CHANGE = "must_change"  # cần sửa
    REVIEW = "review"  # cần xem xét
    NONE = "none"  # không ảnh hưởng


class VerificationStatus(StrEnum):
    PENDING = "pending"  # chưa qua Node 5
    VERIFIED = "verified"
    UNVERIFIED = "unverified"  # trích dẫn không khớp văn bản
    NEEDS_MANUAL = "needs_manual"  # thiếu căn cứ / không chắc chắn → hàng xử lý thủ công


class Citation(BaseModel):
    document: str = Field(examples=["50/2024/TT-NHNN as amended by 77/2025/TT-NHNN"])
    article: str
    clause: str | None = None
    point: str | None = None
    quote: str = Field(min_length=1, description="đoạn trích nguyên văn, Node 5 so khớp chuỗi")


class ImpactRecord(BaseModel):
    impact_id: str
    change_id: str
    process_id: str = Field(examples=["QT-IT-03"])
    affected_section: str = Field(examples=["Bước 4"])
    impact_level: ImpactLevel
    gap_description: str
    recommended_action: str
    responsible_department: list[str] = Field(min_length=1)
    deadline: date
    citations: list[Citation] = Field(min_length=1)
    verification_status: VerificationStatus = VerificationStatus.PENDING
    confidence: float = Field(ge=0.0, le=1.0)

    @model_validator(mode="after")
    def _check(self) -> "ImpactRecord":
        if self.impact_level is ImpactLevel.NONE and self.recommended_action:
            raise ValueError("dòng không ảnh hưởng không được có recommended_action")
        return self

    @property
    def is_ready_for_review(self) -> bool:
        """Chỉ dòng đã kiểm chứng mới vào phiếu tác động chính thức (cấu hình M2)."""
        return self.verification_status is VerificationStatus.VERIFIED
