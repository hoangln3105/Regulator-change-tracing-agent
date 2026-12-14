"""Bản ghi thay đổi do Node 1 (Change Extraction) sinh ra, Node 2 (Consolidation) tiêu thụ."""

from datetime import date
from enum import StrEnum

from pydantic import BaseModel, Field, model_validator


class ChangeType(StrEnum):
    MODIFY = "modify"  # sửa đổi, bổ sung nội dung đơn vị đã có
    ADD = "add"  # bổ sung đơn vị mới (vd. Điều 8a)
    REPEAL = "repeal"  # bãi bỏ
    REPLACE = "replace"  # thay thế toàn bộ (thường là phụ lục, biểu mẫu)


class EffectivePeriod(BaseModel):
    """Một mốc hiệu lực cho một nhóm đối tượng.

    TT 77/2025 có mốc chung 01/03/2026 và mốc riêng 01/10/2026 cho đơn vị chỉ phục vụ khách hàng
    tổ chức, nên một thay đổi có thể mang nhiều mốc.
    """

    effective_date: date
    applicable_subject: str = Field(default="all", examples=["all", "don_vi_chi_to_chuc"])


class ChangeRecord(BaseModel):
    change_id: str = Field(examples=["TT77_2025_Dieu8_Khoan5"])
    source_document: str = Field(examples=["77/2025/TT-NHNN"], description="văn bản sửa đổi")
    source_location: str = Field(
        examples=["Điều 5, Khoản 3"], description="vị trí câu sửa đổi trong văn bản sửa đổi"
    )
    target_document: str = Field(examples=["50/2024/TT-NHNN"], description="văn bản bị sửa")
    change_type: ChangeType
    affected_article: str = Field(examples=["Điều 8"])
    affected_clause: str | None = Field(default=None, examples=["Khoản 5"])
    affected_point: str | None = Field(default=None, examples=["Điểm a"])
    new_text: str | None = Field(default=None, description="None khi change_type = repeal")
    effective: list[EffectivePeriod] = Field(min_length=1)

    @model_validator(mode="after")
    def _check(self) -> "ChangeRecord":
        if self.change_type is ChangeType.REPEAL:
            if self.new_text is not None:
                raise ValueError("thay đổi bãi bỏ không được có new_text")
        elif not self.new_text:
            raise ValueError(f"thay đổi {self.change_type} phải có new_text")
        if self.affected_point is not None and self.affected_clause is None:
            raise ValueError("có affected_point thì phải có affected_clause")
        subjects = [p.applicable_subject for p in self.effective]
        if len(subjects) != len(set(subjects)):
            raise ValueError("mỗi applicable_subject chỉ có một mốc hiệu lực")
        return self
