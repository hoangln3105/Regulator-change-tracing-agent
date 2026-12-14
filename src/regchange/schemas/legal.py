"""Văn bản pháp quy và các phiên bản Điều/Khoản/Điểm theo ngày hiệu lực."""

from datetime import date
from enum import StrEnum

from pydantic import BaseModel, Field, model_validator


class UnitLevel(StrEnum):
    ARTICLE = "article"  # Điều
    CLAUSE = "clause"  # Khoản
    POINT = "point"  # Điểm
    APPENDIX = "appendix"  # Phụ lục


class LegalDocument(BaseModel):
    doc_id: str = Field(examples=["50_2024_TT-NHNN"])
    so_hieu: str = Field(examples=["50/2024/TT-NHNN"])
    loai_van_ban: str = Field(examples=["Thông tư"])
    co_quan: str = Field(examples=["NHNN"])
    ngay_ban_hanh: date
    ngay_hieu_luc: date
    source_url: str
    amends: list[str] = Field(default_factory=list, description="so_hieu các văn bản bị sửa đổi")


class LegalUnitVersion(BaseModel):
    """Một phiên bản nội dung của một đơn vị Điều/Khoản/Điểm trong văn bản gốc.

    Mỗi lần sửa đổi sinh một phiên bản mới; truy vấn "có hiệu lực tại ngày X" chọn phiên bản
    có effective_from <= X < effective_to.
    """

    unit_path: str = Field(examples=["50/2024/TT-NHNN/D8/K5"])
    document: str = Field(description="so_hieu văn bản gốc chứa đơn vị này")
    level: UnitLevel
    article: str = Field(examples=["Điều 8"])
    clause: str | None = Field(default=None, examples=["Khoản 5"])
    point: str | None = Field(default=None, examples=["Điểm a"])
    text: str | None = Field(description="None nếu phiên bản này là trạng thái bị bãi bỏ")
    version: int = Field(ge=1)
    effective_from: date
    effective_to: date | None = None
    applicable_subject: str = "all"
    introduced_by: str = Field(description="so_hieu văn bản tạo ra phiên bản này")

    @model_validator(mode="after")
    def _check(self) -> "LegalUnitVersion":
        if self.effective_to is not None and self.effective_to <= self.effective_from:
            raise ValueError("effective_to phải sau effective_from")
        if self.level is UnitLevel.CLAUSE and self.clause is None:
            raise ValueError("đơn vị cấp khoản phải có clause")
        if self.level is UnitLevel.POINT and (self.clause is None or self.point is None):
            raise ValueError("đơn vị cấp điểm phải có clause và point")
        return self
