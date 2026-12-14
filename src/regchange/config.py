"""Cấu hình đọc từ `.env`. Mọi hằng số phụ thuộc môi trường tập trung ở đây."""

from functools import lru_cache
from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

NhaCungCap = Literal["anthropic", "openai"]

_TIEN_TO = {"anthropic": ("claude-",), "openai": ("gpt-", "o1", "o3", "o4")}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "postgresql+psycopg://regchange:regchange@localhost:5434/regchange"

    # --- LLM cho dữ liệu công khai (văn bản pháp quy) ---
    llm_provider: NhaCungCap = "anthropic"
    """Đổi sang `openai` thì phải đổi cả `model_large`/`model_small` sang tên model OpenAI."""
    llm_base_url: str = ""
    """Để trống dùng endpoint mặc định. Đặt để trỏ sang endpoint tương thích OpenAI."""
    llm_api_key: str = ""
    model_large: str = "claude-opus-5-5"
    """Node 4 (Gap Analysis) — bước duy nhất cần suy luận ngữ nghĩa nặng."""
    model_small: str = "claude-haiku-5-5"
    """Node 1 fallback, Node 3 xác nhận, Node 5 fallback — các bước quy tắc là chính."""
    effort_large: str = "high"
    effort_small: str = "low"

    # --- LLM cho dữ liệu nhạy cảm (quy trình nội bộ thật) ---
    internal_base_url: str = ""
    internal_model: str = ""
    """Để trống trong giai đoạn thử nghiệm vì quy trình là dữ liệu mô phỏng.

    Khi nạp quy trình nội bộ thật, trỏ hai trường này sang mô hình tự triển khai; không chỗ nào
    khác trong mã nguồn phải sửa (xem `regchange.llm.router`).
    """

    # --- LLM giám khảo cho LLM-as-judge ---
    judge_provider: NhaCungCap = "anthropic"
    judge_api_key: str = ""
    judge_base_url: str = ""
    model_judge: str = "claude-sonnet-5-5"

    # --- Tracing ---
    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_host: str = ""

    @model_validator(mode="after")
    def _ten_model_khop_nha_cung_cap(self) -> "Settings":
        """Chặn lỗi dễ mắc nhất khi đổi provider: quên đổi tên model, rồi nhận 404 khó hiểu."""
        dung = _TIEN_TO[self.llm_provider]
        for ten in ("model_large", "model_small"):
            gt = getattr(self, ten)
            if gt and not gt.startswith(dung):
                raise ValueError(
                    f"{ten}={gt!r} không phải tên model của {self.llm_provider!r} "
                    f"(mong đợi tiền tố {' hoặc '.join(dung)}). "
                    f"Đổi LLM_PROVIDER hoặc đổi {ten.upper()} trong .env cho khớp."
                )
        return self

    @property
    def judge_cung_nha_cung_cap(self) -> bool:
        """Mục 10 đề xuất yêu cầu giám khảo khác **cả kiến trúc lẫn nhà cung cấp** với mô hình sinh.

        Trả về True khi giám khảo vẫn đang chạy trên cùng nhà cung cấp — khi đó kết quả
        LLM-as-judge phải được ghi là có nguy cơ thiên lệch trong báo cáo.
        """
        return self.judge_provider == self.llm_provider and not self.judge_base_url


@lru_cache
def get_settings() -> Settings:
    return Settings()
