"""Kiểm tra bộ quy trình nội bộ mô phỏng trong `data/processes/`.

Các quy trình này là dữ liệu **mô phỏng** do tác giả đồ án soạn. Hai điều cần giữ: chúng phải
hợp lệ về cấu trúc, và chúng phải được đánh dấu rõ là mô phỏng — mục 8 đề xuất tách dữ liệu nhạy
cảm sang mô hình tự triển khai, nên một quy trình thật lọt vào đây là sự cố dữ liệu, không phải
lỗi nhỏ.
"""

from pathlib import Path

import pytest

from regchange.dataio import nap_processes

QUY_TRINH = Path("data/processes")

can_quy_trinh = pytest.mark.skipif(
    not any(QUY_TRINH.glob("*.json")) and not any(QUY_TRINH.glob("*.y*ml")),
    reason=f"chưa soạn quy trình mô phỏng nào ({QUY_TRINH})",
)


@can_quy_trinh
def test_moi_quy_trinh_validate_duoc():
    assert nap_processes(QUY_TRINH)


@can_quy_trinh
def test_process_id_khong_trung():
    ids = [q.process_id for q in nap_processes(QUY_TRINH)]
    trung = sorted({i for i in ids if ids.count(i) > 1})
    assert trung == [], f"process_id bị trùng: {trung}"


@can_quy_trinh
def test_moi_quy_trinh_deu_danh_dau_la_mo_phong():
    that = [q.process_id for q in nap_processes(QUY_TRINH) if not q.is_simulated]
    assert that == [], (
        f"quy trình chưa đánh dấu is_simulated: {that} — nếu đây là quy trình thật thì không "
        f"được để trong repo, xem mục 8 đề xuất về dữ liệu nhạy cảm"
    )


@can_quy_trinh
def test_quy_trinh_du_dai_de_co_the_bi_anh_huong():
    """Quy trình một bước không phân biệt được must_change với review, nên không dùng để đo."""
    ngan = [q.process_id for q in nap_processes(QUY_TRINH) if len(q.steps) < 3]
    assert ngan == [], f"quy trình dưới 3 bước: {ngan}"


@can_quy_trinh
def test_moi_quy_trinh_ghi_nguon_tham_chieu():
    """Mỗi quy trình phải dẫn được tài liệu công khai mà các bước của nó dựa vào.

    Đây là ràng buộc về xuất xứ, không phải về cú pháp: một quy trình mô phỏng không dẫn nguồn
    nào thì không phân biệt được với một quy trình bịa ra, và báo cáo không biện minh được rằng
    các bước phản ánh thực tế vận hành.
    """
    thieu = [q.process_id for q in nap_processes(QUY_TRINH) if not q.sources]
    assert thieu == [], f"quy trình chưa ghi nguồn tham chiếu: {thieu}"
