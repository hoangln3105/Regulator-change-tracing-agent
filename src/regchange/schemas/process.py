"""Quy trình nội bộ (mô phỏng) — đầu vào của Node 3 và Node 4."""

from pydantic import BaseModel, Field, model_validator


class ProcessStep(BaseModel):
    step_id: str = Field(examples=["Bước 4"])
    text: str


class InternalProcess(BaseModel):
    process_id: str = Field(examples=["QT-IT-03"])
    title: str = Field(examples=["Đăng nhập Mobile Banking"])
    departments: list[str] = Field(min_length=1)
    purpose: str
    scope: str
    legal_basis: list[str] = Field(default_factory=list, description="so_hieu văn bản căn cứ")
    steps: list[ProcessStep] = Field(min_length=1)
    is_simulated: bool = True
    sources: list[str] = Field(
        default_factory=list,
        description=(
            "Tài liệu công khai mà các bước dựa vào, ghi kèm vị trí (trang/điều). "
            "Quy trình mô phỏng không dẫn nguồn thì không phân biệt được với quy trình bịa."
        ),
    )

    @model_validator(mode="after")
    def _check(self) -> "InternalProcess":
        ids = [s.step_id for s in self.steps]
        if len(ids) != len(set(ids)):
            raise ValueError("step_id bị trùng")
        return self
