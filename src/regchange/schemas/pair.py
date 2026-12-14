"""Nhãn tầng 2 của golden set: một cặp (điều khoản thay đổi × quy trình nội bộ).

Đây là nhãn tham chiếu để chấm Node 3 (truy xuất đúng quy trình) và Node 4 (kết luận đúng mức độ
ảnh hưởng). Mỗi dòng là một phán đoán của người gán nhãn, nên schema ở đây ràng buộc theo đúng
phép thử trong `docs/annotation-guideline.md` chứ không chỉ theo kiểu dữ liệu.
"""

from datetime import date

from pydantic import BaseModel, Field, model_validator

from regchange.schemas.impact import ImpactLevel


class PairLabel(BaseModel):
    change_id: str
    process_id: str
    impact_level: ImpactLevel
    affected_section: list[str] = Field(
        default_factory=list, description="step_id các bước bị ảnh hưởng", examples=[["Bước 4"]]
    )
    reason: str = Field(min_length=1, description="căn cứ cụ thể, không ghi chung chung")
    annotated_on: date = Field(description="ngày gán; dùng để tách lần gán đầu và lần gán lại")
    round: int = Field(default=1, ge=1, description="1 = lần gán đầu, 2 = gán lại sau ~2 tuần")

    @model_validator(mode="after")
    def _check(self) -> "PairLabel":
        if self.impact_level is ImpactLevel.MUST_CHANGE and not self.affected_section:
            raise ValueError(
                "nhãn must_change phải ghi affected_section — phép thử của hướng dẫn là "
                "'chỉ ra được bước cụ thể phải sửa'; không chỉ ra được thì hạ xuống review"
            )
        if self.impact_level is ImpactLevel.NONE and self.affected_section:
            raise ValueError("nhãn none không được có affected_section")
        return self

    @property
    def cap(self) -> tuple[str, str]:
        return (self.change_id, self.process_id)
