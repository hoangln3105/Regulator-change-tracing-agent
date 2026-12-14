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
