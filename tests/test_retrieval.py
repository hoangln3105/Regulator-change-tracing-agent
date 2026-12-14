"""Tìm kiếm BM25 trên kho quy trình nội bộ — đầu vào lọc sớm của Node 3."""

import pytest

from regchange.retrieval.bm25 import BM25Index
from regchange.schemas import InternalProcess, ProcessStep


def _qt(pid: str, title: str, *steps: str) -> InternalProcess:
    return InternalProcess(
        process_id=pid,
        title=title,
        departments=["Công nghệ thông tin"],
        purpose=f"Mục đích của {title}",
        scope="Toàn hàng",
        steps=[ProcessStep(step_id=f"Bước {i + 1}", text=t) for i, t in enumerate(steps)],
    )


@pytest.fixture
def index() -> BM25Index:
    return BM25Index(
        [
            _qt("QT-IT-01", "Đăng nhập Mobile Banking", "Cho phép ghi nhớ mật khẩu đăng nhập."),
            _qt("QT-IT-02", "Phát hành phiên bản ứng dụng", "Cho phép người dùng cài bản cũ hơn."),
            _qt("QT-OP-01", "Mở thẻ tín dụng", "Thẩm định hồ sơ khách hàng."),
            _qt("QT-HR-01", "Tuyển dụng nhân sự", "Đăng tin tuyển dụng."),
        ]
    )


def test_tra_ve_quy_trinh_lien_quan_nhat_truoc(index):
    ket_qua = index.search("ghi nhớ mật khẩu đăng nhập", k=2)
    assert ket_qua[0] == "QT-IT-01"


def test_gioi_han_dung_k_ket_qua(index):
    assert len(index.search("mật khẩu", k=2)) == 2
    assert len(index.search("mật khẩu", k=10)) == 4


def test_tim_kiem_doc_ca_tieu_de_va_cac_buoc(index):
    """Điều khoản có thể khớp tiêu đề quy trình chứ không khớp bước nào."""
    assert "QT-OP-01" in index.search("thẻ tín dụng", k=2)


def test_truy_van_khong_lien_quan_khong_lam_vo(index):
    assert len(index.search("xyz không có trong kho", k=3)) == 3


def test_kho_rong_tra_ve_rong():
    assert BM25Index([]).search("bất kỳ", k=5) == []
