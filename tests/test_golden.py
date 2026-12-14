"""Kiểm tra bộ nhãn **thật** trong `data/golden/`. Chạy sau mỗi buổi gán nhãn.

    uv run pytest tests/test_golden.py tests/test_processes.py -v

Khác các file test còn lại: ở đây không có dữ liệu dựng sẵn, mọi test đọc thẳng file nhãn và
**bỏ qua** khi file chưa có. Bộ nhãn là đóng góp chính của đồ án và được gõ tay trong nhiều buổi,
nên nó cần một lớp kiểm tra riêng, chạy được bất cứ lúc nào, không phụ thuộc phần chạy LLM.
"""

from pathlib import Path

import pytest

from regchange.dataio import nap_pairs, nap_processes, nap_units
from regchange.golden import doc_yaml_changes, doi_chieu_new_text
from regchange.labeling import muc_hop_le
from regchange.schemas import ChangeType, ImpactLevel
from regchange.units import unit_path

YAML_THAY_DOI = Path("data/golden/dev/tt77_changes.yaml")
NHAN_CAP = Path("data/golden/dev/pairs.jsonl")
NHAN_CAP_VONG_HAI = Path("data/golden/dev/pairs_round2.jsonl")
DON_VI_GOC = Path("data/processed/legal/50_2024_TT-NHNN.units.jsonl")
VAN_BAN_SUA = Path("data/processed/legal/77_2025_TT-NHNN.txt")
QUY_TRINH = Path("data/processes")

can_nhan_thay_doi = pytest.mark.skipif(
    not YAML_THAY_DOI.exists(), reason=f"chưa gán nhãn tầng 1 ({YAML_THAY_DOI})"
)
can_nhan_cap = pytest.mark.skipif(
    not NHAN_CAP.exists(), reason=f"chưa gán nhãn tầng 2 ({NHAN_CAP})"
)


# ---------------------------------------------------------------- tầng 1


@can_nhan_thay_doi
def test_nhan_thay_doi_validate_duoc():
    assert doc_yaml_changes(YAML_THAY_DOI), "file nhãn rỗng"


@can_nhan_thay_doi
@pytest.mark.skipif(not VAN_BAN_SUA.exists(), reason="chưa trích xuất văn bản sửa đổi")
def test_new_text_khop_nguyen_van_van_ban_sua_doi():
    """Node 5 chấm độ chính xác trích dẫn so với nhãn này. Nhãn chép sai thì số đo vô nghĩa."""
    loi = doi_chieu_new_text(
        doc_yaml_changes(YAML_THAY_DOI), VAN_BAN_SUA.read_text(encoding="utf-8")
    )
    assert loi == []


@can_nhan_thay_doi
@pytest.mark.skipif(not DON_VI_GOC.exists(), reason="chưa trích xuất văn bản gốc")
def test_modify_tro_toi_don_vi_da_co_con_add_thi_chua_co():
    """Chốt cái bẫy lớn nhất của hướng dẫn: câu lệnh luôn mở đầu "Sửa đổi, **bổ sung**…".

    Quy tắc quyết định không nằm ở chữ "bổ sung" mà ở chỗ đơn vị đích **đã có trong TT 50 chưa**.
    Test này kiểm đúng điều đó trên dữ liệu thật, nên nó bắt được nhãn gán nhầm loại — loại lỗi
    mà `score_changes` sẽ tính thành vừa bỏ sót vừa bắt nhầm.
    """
    co_san = {u.unit_path for u in nap_units(DON_VI_GOC)}
    sai = []
    for c in doc_yaml_changes(YAML_THAY_DOI):
        duong_dan = unit_path(
            c.target_document, c.affected_article, c.affected_clause, c.affected_point
        )
        da_ton_tai = duong_dan in co_san
        if c.change_type is ChangeType.ADD and da_ton_tai:
            sai.append(f"{c.change_id}: gán 'add' nhưng {duong_dan} đã có trong văn bản gốc")
        elif c.change_type is not ChangeType.ADD and not da_ton_tai:
            sai.append(
                f"{c.change_id}: gán '{c.change_type.value}' nhưng {duong_dan} "
                f"không có trong văn bản gốc"
            )
    assert sai == [], "\n".join(sai)


# ---------------------------------------------------------------- tầng 2


@can_nhan_cap
def test_nhan_cap_validate_duoc():
    assert nap_pairs(NHAN_CAP), "file nhãn rỗng"


@can_nhan_cap
def test_khong_gan_trung_mot_cap_hai_lan():
    """Gán trùng làm lệch mọi tỷ lệ phía sau, và thường là dấu hiệu đã nối sai phiên gán nhãn."""
    da_thay: dict[tuple[str, str], int] = {}
    for n in nap_pairs(NHAN_CAP):
        da_thay[n.cap] = da_thay.get(n.cap, 0) + 1
    trung = [f"{c} × {p}" for (c, p), so in da_thay.items() if so > 1]
    assert trung == [], f"cặp bị gán nhiều lần: {trung}"


@can_nhan_cap
def test_file_vong_mot_khong_lan_nhan_vong_hai():
    """Lẫn vòng 2 vào vòng 1 thì kappa đang so một phần dữ liệu với chính nó."""
    lan = [n.cap for n in nap_pairs(NHAN_CAP) if n.round != 1]
    assert lan == []


@can_nhan_cap
@pytest.mark.skipif(
    not Path("data/golden/dev/tt77_changes.jsonl").exists(), reason="chưa dịch nhãn tầng 1"
)
def test_nhan_cap_tro_toi_change_id_co_that():
    from regchange.dataio import nap_changes

    co_san = {c.change_id for c in nap_changes(Path("data/golden/dev/tt77_changes.jsonl"))}
    thieu = sorted({n.change_id for n in nap_pairs(NHAN_CAP)} - co_san)
    assert thieu == [], f"change_id không có trong nhãn tầng 1: {thieu}"


@can_nhan_cap
def test_nhan_cap_tro_toi_quy_trinh_va_buoc_co_that():
    """`affected_section` chỉ sai một chữ là Node 4 không bao giờ khớp được chỗ đó.

    Giá trị hợp lệ gồm cả các mục văn bản (`Mục đích`, `Phạm vi`), không chỉ `step_id`: khi quy
    định mới mở rộng diện áp dụng thì chỗ phải sửa là câu phạm vi chứ không bước nào sai cả.
    """
    quy_trinh = {q.process_id: muc_hop_le(q) for q in nap_processes(QUY_TRINH)}
    sai = []
    for n in nap_pairs(NHAN_CAP):
        if n.process_id not in quy_trinh:
            sai.append(f"{n.cap}: không có quy trình {n.process_id}")
            continue
        la = sorted(set(n.affected_section) - quy_trinh[n.process_id])
        if la:
            sai.append(f"{n.cap}: giá trị không có trong quy trình: {la}")
    assert sai == [], "\n".join(sai)


@can_nhan_cap
def test_co_du_ca_ba_muc_anh_huong():
    """Thiếu `none` thì không đo được precision; thiếu `must_change` thì không đo được recall.

    Hướng dẫn yêu cầu gán **đủ 20 quy trình** cho mỗi thay đổi đã chọn, kể cả quy trình chắc
    chắn không ảnh hưởng, đúng vì lý do này.
    """
    co = {n.impact_level for n in nap_pairs(NHAN_CAP)}
    thieu = sorted(m.value for m in ImpactLevel if m not in co)
    assert thieu == [], f"chưa có nhãn nào ở mức: {thieu}"


@pytest.mark.skipif(not NHAN_CAP_VONG_HAI.exists(), reason="chưa gán lại vòng 2 (đầu việc H2)")
def test_vong_hai_chi_gan_lai_cap_da_co_o_vong_mot():
    vong1 = {n.cap for n in nap_pairs(NHAN_CAP)}
    la = sorted(n.cap for n in nap_pairs(NHAN_CAP_VONG_HAI) if n.cap not in vong1)
    assert la == [], f"vòng 2 có cặp chưa từng gán ở vòng 1: {la}"
