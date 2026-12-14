"""Giao diện gọi LLM và một hiện thực dùng SDK chính thức của Anthropic.

`LLMClient` là điểm mở rộng: muốn chạy mô hình tự triển khai (Qwen, Gemma…) thì viết một lớp
khác có cùng phương thức `complete`, không phải sửa node nào. Các node chỉ phụ thuộc giao diện
này, đúng yêu cầu ở mục 8 đề xuất.
"""

from dataclasses import dataclass
from typing import Protocol


class LLMRefusal(RuntimeError):
    """Mô hình từ chối trả lời. Giữ riêng để phân tích lỗi phân biệt được với lỗi mạng."""


@dataclass(frozen=True)
class LLMResponse:
    text: str
    input_tokens: int = 0
    output_tokens: int = 0


class LLMClient(Protocol):
    def complete(
        self,
        prompt: str,
        *,
        system: str | None = None,
        max_tokens: int = 16000,
        effort: str | None = None,
    ) -> LLMResponse: ...


class AnthropicClient:
    """Gọi Claude qua SDK chính thức.

    `fallbacks` bật sẵn: khi bộ lọc an toàn từ chối một yêu cầu, API tự chạy lại trên mô hình
    dự phòng trong cùng lời gọi thay vì trả về tay trắng — đáng bật vì văn bản pháp quy ngành
    ngân hàng có nhiều từ ngữ về gian lận, tấn công, giả mạo.
    """

    def __init__(
        self,
        model: str,
        api_key: str | None = None,
        base_url: str | None = None,
        effort: str = "high",
        fallbacks: bool = True,
    ) -> None:
        from anthropic import Anthropic  # nhập chậm: gói chỉ cần khi thực sự gọi LLM

        kwargs = {}
        if api_key:
            kwargs["api_key"] = api_key
        if base_url:
            kwargs["base_url"] = base_url
        self._client = Anthropic(**kwargs)
        self._model = model
        self._effort = effort
        self._fallbacks = fallbacks

    def complete(
        self,
        prompt: str,
        *,
        system: str | None = None,
        max_tokens: int = 16000,
        effort: str | None = None,
    ) -> LLMResponse:
        request = {
            "model": self._model,
            "max_tokens": max_tokens,
            "output_config": {"effort": effort or self._effort},
            "messages": [{"role": "user", "content": prompt}],
        }
        if system:
            request["system"] = system

        if self._fallbacks:
            response = self._client.beta.messages.create(
                betas=["server-side-fallback-2026-07-01"], fallbacks="default", **request
            )
        else:
            response = self._client.messages.create(**request)

        if response.stop_reason == "refusal":
            chi_tiet = getattr(response, "stop_details", None)
            raise LLMRefusal(f"mô hình từ chối trả lời ({getattr(chi_tiet, 'category', None)})")

        text = "".join(block.text for block in response.content if block.type == "text")
        return LLMResponse(
            text=text,
            input_tokens=response.usage.input_tokens,
            output_tokens=response.usage.output_tokens,
        )
