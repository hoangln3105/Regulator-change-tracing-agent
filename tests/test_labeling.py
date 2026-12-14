"""Công cụ gán nhãn: schema nhãn cặp, nạp tầng 1 từ YAML, và trạng thái phiên gán nhãn.

Toàn bộ golden set được gán bằng tay bởi **một người** trong vài tuần. Hai rủi ro lớn nhất không
phải là lỗi thuật toán mà là lỗi thao tác: gõ sai nguyên văn điều khoản, và gán lại nhầm cặp đã
gán. Các test ở đây khóa chặt hai rủi ro đó.
"""

from datetime import date

import pytest
from pydantic import ValidationError

from regchange.golden import MOC_HIEU_LUC, doc_yaml_changes, doi_chieu_new_text
from regchange.labeling import cap_can_gan, chon_mau_gan_lai
from regchange.schemas import ChangeType, ImpactLevel, InternalProcess, PairLabel

# ---------------------------------------------------------------- tầng 2: schema nhãn cặp


def nhan(**kwargs) -> PairLabel:
    mac_dinh = {
        "change_id": "TT77_2025_D8_K5",
        "process_id": "QT-IT-03",
        "impact_level": ImpactLevel.MUST_CHANGE,
        "affected_section": ["Bước 4"],
        "reason": "Bước 4 cho phép ghi nhớ mật khẩu, trái khoản 5 Điều 8 mới.",
        "annotated_on": date(2026, 11, 20),
    }
    return PairLabel.model_validate(mac_dinh | kwargs)


def test_nhan_cap_hop_le_giu_du_truong():
    n = nhan()
    assert n.impact_level is ImpactLevel.MUST_CHANGE
    assert n.affected_section == ["Bước 4"]
    assert n.round == 1


def test_must_change_phai_chi_ra_buoc_cu_the():
    """Phép thử quyết định của hướng dẫn là "chỉ ra được bước phải sửa".

    Không chỉ ra được thì theo hướng dẫn phải hạ xuống `review`. Schema chặn ở đây để nhãn
    `must_change` không bị gán theo cảm tính — đó chính là loại nhãn làm hỏng độ đồng thuận.
    """
    with pytest.raises(ValidationError, match="affected_section"):
        nhan(affected_section=[])


def test_none_khong_duoc_chi_ra_buoc_bi_anh_huong():
    with pytest.raises(ValidationError, match="affected_section"):
        nhan(impact_level=ImpactLevel.NONE, affected_section=["Bước 4"])


def test_none_van_bat_buoc_ghi_ly_do():
    """`none` là mẫu âm, cần cho precision. Lý do là thứ kiểm được khi gán lại sau 2 tuần."""
    with pytest.raises(ValidationError):
        nhan(impact_level=ImpactLevel.NONE, affected_section=[], reason="")


def test_review_khong_bat_buoc_chi_ra_buoc():
    """`review` nghĩa là chưa đủ căn cứ kết luận, nên không thể đòi chỉ ra bước cụ thể."""
    n = nhan(impact_level=ImpactLevel.REVIEW, affected_section=[])
    assert n.impact_level is ImpactLevel.REVIEW


# ---------------------------------------------------------------- tầng 1: nạp YAML


YAML_MAU = """
defaults:
  source_document: "77/2025/TT-NHNN"
  target_document: "50/2024/TT-NHNN"
  effective: chung

changes:
  - change_id: TT77_2025_D1_K1_Dd
    source_location: "Điều 1, Khoản 1"
    change_type: add
    affected_article: "Điều 1"
    affected_clause: "Khoản 1"
    affected_point: "Điểm d"
    new_text: |-
      d) Hoạt động cung ứng dịch vụ Tiền di động;

  - change_id: TT77_2025_PL01
    source_location: "Điều 10"
    change_type: replace
    affected_article: "Phụ lục số 01"
    effective: ba_moc
    new_text: "Nội dung phụ lục mới"
"""


def test_yaml_dien_gia_tri_mac_dinh_cho_moi_ban_ghi(tmp_path):
    """19/21 bản ghi dùng chung ba trường này. Lặp lại bằng tay là 57 lần gõ thừa."""
    path = tmp_path / "changes.yaml"
    path.write_text(YAML_MAU, encoding="utf-8")

    changes = doc_yaml_changes(path)

    assert [c.change_id for c in changes] == ["TT77_2025_D1_K1_Dd", "TT77_2025_PL01"]
    assert all(c.source_document == "77/2025/TT-NHNN" for c in changes)
    assert all(c.target_document == "50/2024/TT-NHNN" for c in changes)
    assert changes[0].change_type is ChangeType.ADD


def test_ten_goi_tat_cua_moc_hieu_luc_duoc_khai_trien(tmp_path):
    """TT 77 có ba mốc hiệu lực. Chép tay khối JSON 3 dòng đó vào từng bản ghi là chỗ sinh lỗi."""
    path = tmp_path / "changes.yaml"
    path.write_text(YAML_MAU, encoding="utf-8")

    changes = doc_yaml_changes(path)

    assert [p.effective_date for p in changes[0].effective] == [date(2026, 3, 1)]
    assert [(p.effective_date, p.applicable_subject) for p in changes[1].effective] == [
        (date(2026, 3, 1), "all"),
        (date(2026, 7, 1), "don_vi_ca_nhan_va_to_chuc"),
        (date(2026, 10, 1), "don_vi_chi_to_chuc"),
    ]


def test_moc_hieu_luc_viet_thang_van_dung_duoc(tmp_path):
    path = tmp_path / "changes.yaml"
    path.write_text(
        "changes:\n"
        "  - change_id: X\n"
        '    source_document: "77/2025/TT-NHNN"\n'
        '    source_location: "Điều 1"\n'
        '    target_document: "50/2024/TT-NHNN"\n'
        "    change_type: modify\n"
        '    affected_article: "Điều 1"\n'
        '    new_text: "abc"\n'
        "    effective:\n"
        '      - effective_date: "2027-01-01"\n'
        "        applicable_subject: all\n",
        encoding="utf-8",
    )

    changes = doc_yaml_changes(path)

    assert changes[0].effective[0].effective_date == date(2027, 1, 1)


def test_ten_moc_hieu_luc_la_bao_loi_kem_danh_sach_ten_hop_le(tmp_path):
    path = tmp_path / "changes.yaml"
    path.write_text("changes:\n  - change_id: X\n    effective: thang_ba\n", encoding="utf-8")

    with pytest.raises(ValueError, match="chung"):
        doc_yaml_changes(path)


def test_loi_validate_bao_ro_ban_ghi_nao(tmp_path):
    """Nhãn gán tay sai cú pháp là chuyện thường; vết lỗi Pydantic trần không chỉ ra dòng nào."""
    path = tmp_path / "changes.yaml"
    path.write_text(
        "defaults:\n  effective: chung\n"
        "changes:\n"
        "  - change_id: TT77_2025_D9_K2\n"
        '    source_document: "77/2025/TT-NHNN"\n'
        '    source_location: "Điều 9"\n'
        '    target_document: "50/2024/TT-NHNN"\n'
        "    change_type: repeal\n"
        '    affected_article: "Điều 9"\n'
        '    new_text: "không được có nội dung mới"\n',
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="TT77_2025_D9_K2"):
        doc_yaml_changes(path)


def test_trung_change_id_bi_chan(tmp_path):
    path = tmp_path / "changes.yaml"
    path.write_text(
        "defaults:\n"
        '  source_document: "77/2025/TT-NHNN"\n'
        '  target_document: "50/2024/TT-NHNN"\n'
        "  effective: chung\n"
        '  source_location: "Điều 1"\n'
        "  change_type: modify\n"
        '  affected_article: "Điều 1"\n'
        '  new_text: "abc"\n'
        "changes:\n  - change_id: TRUNG\n  - change_id: TRUNG\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="TRUNG"):
        doc_yaml_changes(path)


# ---------------------------------------------------------------- đối chiếu nguyên văn


def test_new_text_khong_co_trong_van_ban_nguon_thi_bi_bao():
    """Node 5 đo độ chính xác trích dẫn **so với nhãn gold**. Gold sai thì số đo vô nghĩa."""
    changes = [
        _change("A", new_text="Khách hàng phải xác thực bằng sinh trắc học"),
        _change("B", new_text="Câu này tôi tự nghĩ ra"),
    ]
    van_ban = "… Khách hàng phải xác thực bằng sinh trắc học khi giao dịch …"

    loi = doi_chieu_new_text(changes, van_ban)

    assert len(loi) == 1
    assert "B" in loi[0]


def test_doi_chieu_bo_qua_khac_biet_vi_tri_dau_thanh_va_xuong_dong():
    """Người gán nhãn chép từ .txt, nơi câu bị ngắt dòng và dấu thanh viết theo kiểu khác."""
    changes = [_change("A", new_text="hòa giải\ntranh chấp")]
    van_ban = "… hoà giải   tranh chấp …"

    assert doi_chieu_new_text(changes, van_ban) == []


def test_doi_chieu_bo_qua_ban_ghi_bai_bo():
    assert doi_chieu_new_text([_change("A", change_type="repeal", new_text=None)], "") == []


def _change(change_id: str, **kwargs):
    from regchange.schemas import ChangeRecord

    mac_dinh = {
        "change_id": change_id,
        "source_document": "77/2025/TT-NHNN",
        "source_location": "Điều 1",
        "target_document": "50/2024/TT-NHNN",
        "change_type": "modify",
        "affected_article": "Điều 1",
        "new_text": "abc",
        "effective": MOC_HIEU_LUC["chung"],
    }
    return ChangeRecord.model_validate(mac_dinh | kwargs)


# ---------------------------------------------------------------- phiên gán nhãn


def _quy_trinh(pid: str) -> InternalProcess:
    return InternalProcess(
        process_id=pid,
        title=f"Quy trình {pid}",
        departments=["CNTT"],
        purpose="…",
        scope="…",
        steps=[{"step_id": "Bước 1", "text": "…"}],
    )


def test_cap_can_gan_bo_qua_cap_da_gan_de_gan_tiep_duoc():
    """160 cặp không gán xong trong một buổi. Không nối lại được thì phải gán lại từ đầu."""
    changes = [_change("C1"), _change("C2")]
    processes = [_quy_trinh("P1"), _quy_trinh("P2")]
    da_gan = [nhan(change_id="C1", process_id="P1")]

    con_lai = cap_can_gan(changes, processes, da_gan)

    assert con_lai == [("C1", "P2"), ("C2", "P1"), ("C2", "P2")]


def test_cap_can_gan_nhom_theo_thay_doi():
    """Gán hết 20 quy trình của một thay đổi rồi mới sang thay đổi sau: đọc điều khoản một lần."""
    changes = [_change("C1"), _change("C2")]
    processes = [_quy_trinh("P1"), _quy_trinh("P2")]

    con_lai = cap_can_gan(changes, processes, [])

    assert con_lai == [("C1", "P1"), ("C1", "P2"), ("C2", "P1"), ("C2", "P2")]


def test_chon_mau_gan_lai_lap_lai_duoc_voi_cung_seed():
    da_gan = [nhan(change_id=f"C{i}", process_id=f"P{i}") for i in range(20)]

    a = chon_mau_gan_lai(da_gan, so_luong=5, seed=42)
    b = chon_mau_gan_lai(da_gan, so_luong=5, seed=42)

    assert [(n.change_id, n.process_id) for n in a] == [(n.change_id, n.process_id) for n in b]
    assert len(a) == 5


def test_chon_mau_gan_lai_chi_lay_vong_mot():
    """Gán lại phải so với lần gán **đầu**. Lấy nhầm nhãn vòng 2 thì kappa so chính nó."""
    da_gan = [nhan(change_id="C1", process_id="P1")] + [
        nhan(change_id="C2", process_id="P2", round=2)
    ]

    mau = chon_mau_gan_lai(da_gan, so_luong=2, seed=1)

    assert [(n.change_id, n.process_id) for n in mau] == [("C1", "P1")]


def test_chon_mau_gan_lai_khong_tra_ve_nhan_cu():
    """Công cụ gán lại tuyệt đối không được hiện nhãn cũ — thấy nhãn cũ là kappa mất giá trị.

    Hàm trả về nhãn đầy đủ để ghi lại cặp nào cần gán, nên trách nhiệm che nhãn thuộc về công cụ;
    test này chốt rằng cặp trả về **có thật** trong lần gán đầu để công cụ không bịa cặp mới.
    """
    da_gan = [nhan(change_id="C1", process_id="P1"), nhan(change_id="C2", process_id="P2")]

    mau = chon_mau_gan_lai(da_gan, so_luong=2, seed=7)

    goc = {(n.change_id, n.process_id) for n in da_gan}
    assert all((n.change_id, n.process_id) in goc for n in mau)


# ── Đường điền bảng: CSV -> PairLabel ──────────────────────────────────────────────────────


def test_doc_muc_do_nhan_ca_so_tat_va_ten_day_du():
    from regchange.labeling import doc_muc_do

    assert doc_muc_do("1") is ImpactLevel.MUST_CHANGE
    assert doc_muc_do("2") is ImpactLevel.REVIEW
    assert doc_muc_do("3") is ImpactLevel.NONE
    assert doc_muc_do(" NONE ") is ImpactLevel.NONE
    assert doc_muc_do("must_change") is ImpactLevel.MUST_CHANGE


def test_doc_muc_do_bao_loi_ro_khi_go_sai():
    from regchange.labeling import doc_muc_do

    with pytest.raises(ValueError, match="1/2/3"):
        doc_muc_do("co")


def test_doc_buoc_chap_nhan_so_tran_va_danh_sach():
    from regchange.labeling import doc_buoc

    assert doc_buoc("") == []
    assert doc_buoc("2") == ["Bước 2"]
    assert doc_buoc("2,4") == ["Bước 2", "Bước 4"]
    assert doc_buoc(" 2 ,  4 ") == ["Bước 2", "Bước 4"]
    assert doc_buoc("Bước 3") == ["Bước 3"]


def test_dong_form_nhan_none_tu_dien_ly_do():
    """Nhãn `none` chỉ có đúng một điều để nói, bắt gõ 60 lần là mời người gán gõ bừa."""
    from regchange.labeling import LY_DO_MAC_DINH_NONE, dong_form_thanh_pair

    n = dong_form_thanh_pair(
        {"change_id": "C1", "process_id": "P1", "muc_do": "3", "buoc": "", "ly_do": ""},
        so_dong=2,
        ngay=date(2026, 12, 14),
    )
    assert n.impact_level is ImpactLevel.NONE
    assert n.reason == LY_DO_MAC_DINH_NONE
    assert n.affected_section == []


def test_dong_form_must_change_bat_buoc_ghi_ly_do_that():
    from regchange.labeling import dong_form_thanh_pair

    with pytest.raises(ValueError, match="dòng 5"):
        dong_form_thanh_pair(
            {"change_id": "C1", "process_id": "P1", "muc_do": "1", "buoc": "2", "ly_do": ""},
            so_dong=5,
            ngay=date(2026, 12, 14),
        )


def test_dong_form_must_change_bat_buoc_chi_ra_buoc():
    from regchange.labeling import dong_form_thanh_pair

    with pytest.raises(ValueError, match="dòng 7"):
        dong_form_thanh_pair(
            {"change_id": "C1", "process_id": "P1", "muc_do": "1", "buoc": "", "ly_do": "vì X"},
            so_dong=7,
            ngay=date(2026, 12, 14),
        )


def test_dong_form_bo_qua_dong_chua_dien():
    """Điền dở rồi nghỉ là chuyện thường; dòng trống phải là 'chưa gán', không phải lỗi."""
    from regchange.labeling import dong_form_thanh_pair

    n = dong_form_thanh_pair(
        {"change_id": "C1", "process_id": "P1", "muc_do": "", "buoc": "", "ly_do": ""},
        so_dong=3,
        ngay=date(2026, 12, 14),
    )
    assert n is None


def test_doc_buoc_nhan_ca_muc_van_ban_ngoai_cac_buoc():
    """Thiếu sót có thể nằm ở câu phạm vi hoặc mục đích, không nằm ở bước nào.

    Ép một thiếu sót như thế vào một `step_id` gần đúng là làm hỏng chuẩn mà Node 4 bị chấm:
    hệ thống chỉ đúng chỗ sẽ bị tính là sai.
    """
    from regchange.labeling import doc_buoc

    assert doc_buoc("Phạm vi") == ["Phạm vi"]
    assert doc_buoc("pham vi") == ["Phạm vi"]
    assert doc_buoc("Mục đích") == ["Mục đích"]
    assert doc_buoc("Phạm vi, 5") == ["Phạm vi", "Bước 5"]


def test_doc_buoc_tach_duoc_bang_dau_cham_phay():
    """Lý do thường chứa dấu phẩy, nên người gán hay dùng `;` để ngăn cách danh sách bước."""
    from regchange.labeling import doc_buoc

    assert doc_buoc("Phạm vi; Bước 5") == ["Phạm vi", "Bước 5"]
    assert doc_buoc("2;4") == ["Bước 2", "Bước 4"]


def test_muc_hop_le_gom_cac_buoc_va_muc_van_ban():
    from regchange.labeling import muc_hop_le

    q = InternalProcess(
        process_id="P1",
        title="t",
        departments=["D"],
        purpose="p",
        scope="s",
        steps=[{"step_id": "Bước 1", "text": "x"}],
        sources=["n"],
    )
    assert muc_hop_le(q) == {"Bước 1", "Mục đích", "Phạm vi"}
