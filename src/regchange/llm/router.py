"""Định tuyến lời gọi LLM theo mức nhạy cảm của dữ liệu.

Mục 8 đề xuất: khi hệ thống được nạp quy trình nội bộ **thật**, phần xử lý dữ liệu đó phải chuyển
sang mô hình tự triển khai thay vì gửi nguyên văn ra dịch vụ bên ngoài. Toàn bộ mã nguồn gọi LLM
qua lớp này, nên việc chuyển đổi chỉ cần sửa cấu hình ở một điểm.

Quy tắc an toàn: **thiếu client cho một mức nhạy cảm thì báo lỗi, không bao giờ rơi về client
khác.** Rơi về client công khai sẽ gửi dữ liệu nhạy cảm ra ngoài mà không ai biết.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum

from regchange.config import Settings
from regchange.llm.client import AnthropicClient, LLMClient, LLMResponse, OpenAIClient


class Sensitivity(StrEnum):
    PUBLIC = "public"
    """Văn bản pháp quy — công khai, gửi ra API thương mại được."""
    INTERNAL = "internal"
    """Quy trình nội bộ ngân hàng — nhạy cảm."""


@dataclass
class Usage:
    """Tổng chi phí token, dùng cho cột "chi phí mỗi sự kiện" trong bảng kết quả."""

    calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0

    def cong(self, response: LLMResponse) -> None:
        self.calls += 1
        self.input_tokens += response.input_tokens
        self.output_tokens += response.output_tokens


def tao_client(
    provider: str,
    *,
    model: str,
    api_key: str | None = None,
    base_url: str | None = None,
    effort: str = "high",
) -> LLMClient:
    """Dựng client theo tên nhà cung cấp. Một điểm duy nhất biết tới tên các lớp cụ thể."""
    if provider == "anthropic":
        return AnthropicClient(model=model, api_key=api_key, base_url=base_url, effort=effort)
    if provider == "openai":
        return OpenAIClient(model=model, api_key=api_key, base_url=base_url, effort=effort)
    raise ValueError(f"nhà cung cấp {provider!r} chưa hỗ trợ — chỉ có 'anthropic' và 'openai'")


class LLMRouter:
    """Định tuyến theo hai trục: mức nhạy cảm của dữ liệu, và quy mô mô hình cần dùng.

    Mục 7 đề xuất: **chỉ Node 4 dùng mô hình quy mô lớn**; Node 1 fallback, Node 3 xác nhận và
    Node 5 fallback đều là bước quy tắc-là-chính nên dùng mô hình nhỏ. Tách hai trục ở đây để
    không node nào phải tự biết tên model.
    """

    def __init__(
        self,
        clients: Mapping[Sensitivity, LLMClient],
        clients_large: Mapping[Sensitivity, LLMClient] | None = None,
    ) -> None:
        self._clients = dict(clients)
        self._clients_large = dict(clients_large or {})
        self.usage = Usage()

    def co_llm(self, sensitivity: Sensitivity) -> bool:
        """False nghĩa là cấu hình chỉ dùng quy tắc — node phải tự xử lý, không được gọi LLM."""
        return sensitivity in self._clients

    def complete(
        self, sensitivity: Sensitivity, prompt: str, large: bool = False, **kwargs
    ) -> LLMResponse:
        kho = self._clients_large if large and self._clients_large else self._clients
        client = kho.get(sensitivity)
        if client is None:
            raise LookupError(
                f"chưa cấu hình LLM cho dữ liệu mức {sensitivity.value!r}; "
                "không rơi về client khác để tránh rò rỉ dữ liệu"
            )
        response = client.complete(prompt, **kwargs)
        self.usage.cong(response)
        return response

    @classmethod
    def from_settings(cls, settings: Settings) -> "LLMRouter":
        """Dựng router từ `.env`. Không có khóa API thì trả về router chế độ chỉ dùng quy tắc."""

        def dung_kho(model: str, effort: str) -> dict[Sensitivity, LLMClient]:
            kho: dict[Sensitivity, LLMClient] = {}
            if settings.llm_api_key:
                kho[Sensitivity.PUBLIC] = tao_client(
                    settings.llm_provider,
                    model=model,
                    api_key=settings.llm_api_key,
                    base_url=settings.llm_base_url or None,
                    effort=effort,
                )
            if settings.internal_base_url and settings.internal_model:
                # Mô hình tự triển khai nói giao diện OpenAI (vLLM, Ollama, LM Studio), nên
                # luôn dùng OpenAIClient ở đây bất kể provider của dữ liệu công khai là gì.
                kho[Sensitivity.INTERNAL] = OpenAIClient(
                    model=settings.internal_model,
                    base_url=settings.internal_base_url,
                    api_key=settings.llm_api_key or "khong-can",
                    effort=effort,
                )
            elif Sensitivity.PUBLIC in kho:
                # Giai đoạn thử nghiệm: quy trình là dữ liệu mô phỏng nên dùng chung client công
                # khai. Khi nạp quy trình thật, đặt INTERNAL_BASE_URL/INTERNAL_MODEL để tách hẳn.
                kho[Sensitivity.INTERNAL] = kho[Sensitivity.PUBLIC]
            return kho

        return cls(
            dung_kho(settings.model_small, settings.effort_small),
            dung_kho(settings.model_large, settings.effort_large),
        )
