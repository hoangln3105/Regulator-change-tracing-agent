"""Cấu hình đọc từ `.env`. Mọi hằng số phụ thuộc môi trường tập trung ở đây."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "postgresql+psycopg://regchange:regchange@localhost:5434/regchange"

    # --- LLM cho dữ liệu công khai (văn bản pháp quy) ---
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
    judge_api_key: str = ""
    judge_base_url: str = ""
    model_judge: str = "claude-sonnet-5-5"

    # --- Tracing ---
    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_host: str = ""

    @property
    def judge_cung_nha_cung_cap(self) -> bool:
        """Mục 10 đề xuất yêu cầu giám khảo khác **cả kiến trúc lẫn nhà cung cấp** với mô hình sinh.

        Trả về True khi giám khảo vẫn đang chạy trên cùng nhà cung cấp — khi đó kết quả
        LLM-as-judge phải được ghi là có nguy cơ thiên lệch trong báo cáo.
        """
        return not self.judge_base_url


@lru_cache
def get_settings() -> Settings:
    return Settings()
