"""Định tuyến LLM theo mức nhạy cảm dữ liệu.

Mục 8 đề xuất: quy trình nội bộ thật là dữ liệu nhạy cảm, phần xử lý chúng phải chuyển sang mô
hình tự triển khai thay vì gửi nguyên văn ra dịch vụ bên ngoài. Yêu cầu kiến trúc đi kèm là tách
sẵn một lớp định tuyến, để việc chuyển đổi sau này chỉ sửa ở một điểm duy nhất.
"""

import pytest

from regchange.llm.client import LLMResponse
from regchange.llm.router import LLMRouter, Sensitivity


class FakeLLM:
    """Client giả, ghi lại mọi prompt đã nhận để test kiểm tra dữ liệu đi đâu."""

    def __init__(self, name: str) -> None:
        self.name = name
        self.da_nhan: list[str] = []

    def complete(self, prompt: str, **kwargs) -> LLMResponse:
        self.da_nhan.append(prompt)
        return LLMResponse(text=f"{self.name}: ok", input_tokens=1, output_tokens=1)


def test_du_lieu_cong_khai_di_ra_client_cong_khai():
    cong_khai, noi_bo = FakeLLM("cong_khai"), FakeLLM("noi_bo")
    router = LLMRouter({Sensitivity.PUBLIC: cong_khai, Sensitivity.INTERNAL: noi_bo})

    router.complete(Sensitivity.PUBLIC, "nội dung văn bản pháp quy")

    assert cong_khai.da_nhan == ["nội dung văn bản pháp quy"]
    assert noi_bo.da_nhan == []


def test_du_lieu_noi_bo_khong_bao_gio_ro_ri_sang_client_cong_khai():
    """Tính chất an toàn quan trọng nhất của lớp này."""
    cong_khai, noi_bo = FakeLLM("cong_khai"), FakeLLM("noi_bo")
    router = LLMRouter({Sensitivity.PUBLIC: cong_khai, Sensitivity.INTERNAL: noi_bo})

    router.complete(Sensitivity.INTERNAL, "quy trình nội bộ của ngân hàng")

    assert noi_bo.da_nhan == ["quy trình nội bộ của ngân hàng"]
    assert cong_khai.da_nhan == []


def test_thieu_client_noi_bo_thi_bao_loi_chu_khong_roi_ve_cong_khai():
    """Rơi về client công khai sẽ gửi dữ liệu nhạy cảm ra ngoài mà không ai biết."""
    router = LLMRouter({Sensitivity.PUBLIC: FakeLLM("cong_khai")})

    with pytest.raises(LookupError, match="internal"):
        router.complete(Sensitivity.INTERNAL, "quy trình nội bộ")


def test_che_do_khong_dung_llm_cho_ablation():
    """Cấu hình chỉ dùng quy tắc: router báo rõ là không có LLM, node tự xử lý."""
    router = LLMRouter({})
    assert not router.co_llm(Sensitivity.PUBLIC)


def test_chi_node_dung_co_large_moi_sang_mo_hinh_lon():
    """Mục 7 đề xuất: chỉ Node 4 dùng mô hình quy mô lớn, các bước còn lại dùng mô hình nhỏ."""
    nho, lon = FakeLLM("nho"), FakeLLM("lon")
    router = LLMRouter({Sensitivity.PUBLIC: nho}, {Sensitivity.PUBLIC: lon})

    router.complete(Sensitivity.PUBLIC, "bước quy tắc là chính")
    router.complete(Sensitivity.PUBLIC, "bước suy luận nặng", large=True)

    assert nho.da_nhan == ["bước quy tắc là chính"]
    assert lon.da_nhan == ["bước suy luận nặng"]


def test_dem_token_de_bao_cao_chi_phi():
    cong_khai = FakeLLM("cong_khai")
    router = LLMRouter({Sensitivity.PUBLIC: cong_khai})

    router.complete(Sensitivity.PUBLIC, "a")
    router.complete(Sensitivity.PUBLIC, "b")

    assert router.usage.calls == 2
    assert router.usage.input_tokens == 2
    assert router.usage.output_tokens == 2


# ── OpenAIClient ──────────────────────────────────────────────────────────────────────────


class _FakeOpenAISDK:
    """Giả SDK OpenAI ở mức thấp nhất đủ dùng: ghi lại request, trả về response dựng sẵn."""

    def __init__(self, finish_reason: str = "stop", refusal: str | None = None) -> None:
        self.request: dict | None = None
        self._finish_reason = finish_reason
        self._refusal = refusal
        self.chat = self  # SDK thật là client.chat.completions.create
        self.completions = self

    def create(self, **kwargs):
        self.request = kwargs
        tin_nhan = type("M", (), {"content": "nội dung trả lời", "refusal": self._refusal})()
        lua_chon = type("C", (), {"message": tin_nhan, "finish_reason": self._finish_reason})()
        dung = type("U", (), {"prompt_tokens": 120, "completion_tokens": 34})()
        return type("R", (), {"choices": [lua_chon], "usage": dung})()


def _client(sdk, **kwargs):
    from regchange.llm.client import OpenAIClient

    c = OpenAIClient(model="gpt-test", api_key="k", **kwargs)
    c._client = sdk
    return c


def test_openai_client_tra_ve_text_va_so_token():
    sdk = _FakeOpenAISDK()
    kq = _client(sdk).complete("câu hỏi", system="vai trò")

    assert kq.text == "nội dung trả lời"
    assert kq.input_tokens == 120
    assert kq.output_tokens == 34


def test_openai_client_dat_system_thanh_tin_nhan_dau():
    """OpenAI không có tham số `system` riêng như Anthropic — phải thành message đầu tiên."""
    sdk = _FakeOpenAISDK()
    _client(sdk).complete("câu hỏi", system="vai trò")

    assert sdk.request["messages"] == [
        {"role": "system", "content": "vai trò"},
        {"role": "user", "content": "câu hỏi"},
    ]


def test_openai_client_bo_system_khi_khong_truyen():
    sdk = _FakeOpenAISDK()
    _client(sdk).complete("câu hỏi")

    assert sdk.request["messages"] == [{"role": "user", "content": "câu hỏi"}]


def test_openai_client_bao_loi_khi_mo_hinh_tu_choi():
    """Giữ cùng loại lỗi với AnthropicClient để phân tích lỗi không phải phân biệt hai đường."""
    from regchange.llm.client import LLMRefusal

    sdk = _FakeOpenAISDK(refusal="không trả lời nội dung này")
    with pytest.raises(LLMRefusal, match="từ chối"):
        _client(sdk).complete("câu hỏi")


def test_openai_client_bao_loi_khi_bi_bo_loc_noi_dung_chan():
    from regchange.llm.client import LLMRefusal

    sdk = _FakeOpenAISDK(finish_reason="content_filter")
    with pytest.raises(LLMRefusal, match="bộ lọc"):
        _client(sdk).complete("câu hỏi")


def test_openai_client_chi_gui_reasoning_effort_khi_duoc_bat():
    """Nhiều model OpenAI trả 400 nếu nhận `reasoning_effort`, nên mặc định phải không gửi."""
    sdk = _FakeOpenAISDK()
    _client(sdk).complete("câu hỏi", effort="high")
    assert "reasoning_effort" not in sdk.request

    sdk2 = _FakeOpenAISDK()
    _client(sdk2, reasoning=True).complete("câu hỏi", effort="high")
    assert sdk2.request["reasoning_effort"] == "high"


# ── Chọn nhà cung cấp từ cấu hình ─────────────────────────────────────────────────────────


def _settings(**kwargs):
    from regchange.config import Settings

    return Settings(_env_file=None, **kwargs)


def test_from_settings_dung_openai_khi_cau_hinh_chon_openai():
    from regchange.llm.client import OpenAIClient

    r = LLMRouter.from_settings(
        _settings(
            llm_provider="openai",
            llm_api_key="k",
            model_large="gpt-test-large",
            model_small="gpt-test-small",
        )
    )

    assert isinstance(r._clients[Sensitivity.PUBLIC], OpenAIClient)
    assert isinstance(r._clients_large[Sensitivity.PUBLIC], OpenAIClient)


def test_from_settings_van_dung_anthropic_theo_mac_dinh():
    from regchange.llm.client import AnthropicClient

    r = LLMRouter.from_settings(_settings(llm_api_key="k"))

    assert isinstance(r._clients[Sensitivity.PUBLIC], AnthropicClient)


def test_cau_hinh_bao_loi_khi_nha_cung_cap_va_ten_model_khong_khop():
    """Lỗi dễ mắc nhất khi đổi provider: quên đổi tên model, rồi nhận 404 không hiểu vì sao."""
    from pydantic import ValidationError

    with pytest.raises(ValidationError, match="model_large"):
        _settings(llm_provider="openai", model_large="claude-opus-5-5")

    with pytest.raises(ValidationError, match="model_small"):
        _settings(llm_provider="anthropic", model_small="gpt-6-luna")


def test_cau_hinh_bao_loi_khi_nha_cung_cap_la_la():
    from pydantic import ValidationError

    with pytest.raises(ValidationError, match="anthropic.*openai|openai.*anthropic"):
        _settings(llm_provider="co-khong-ton-tai")
