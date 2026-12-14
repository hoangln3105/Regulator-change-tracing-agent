"""Nạp và ghi dữ liệu JSONL/YAML dùng chung cho các script thực nghiệm."""

import json
from datetime import date

import pytest

from regchange.dataio import ghi_jsonl, nap_changes, nap_processes, nap_units
from regchange.schemas import InternalProcess, LegalUnitVersion, UnitLevel

UNIT = {
    "unit_path": "50/2024/TT-NHNN/D8/K5",
    "document": "50/2024/TT-NHNN",
    "level": "clause",
    "article": "Điều 8",
    "clause": "Khoản 5",
    "point": None,
    "text": "Không cho phép ghi nhớ mã khóa bí mật.",
    "version": 1,
    "effective_from": "2025-01-01",
    "effective_to": None,
    "applicable_subject": "all",
    "introduced_by": "50/2024/TT-NHNN",
}

QUY_TRINH = {
    "process_id": "QT-IT-01",
    "title": "Đăng nhập Mobile Banking",
    "departments": ["Công nghệ thông tin"],
    "purpose": "Hướng dẫn đăng nhập",
    "scope": "Toàn hàng",
    "steps": [{"step_id": "Bước 1", "text": "Nhập tên đăng nhập."}],
}


def test_nap_units_tu_jsonl(tmp_path):
    f = tmp_path / "u.jsonl"
    f.write_text(json.dumps(UNIT, ensure_ascii=False) + "\n", encoding="utf-8")
    units = nap_units(f)
    assert len(units) == 1
    assert units[0].level is UnitLevel.CLAUSE
    assert units[0].effective_from == date(2025, 1, 1)


def test_bo_qua_dong_trong(tmp_path):
    f = tmp_path / "u.jsonl"
    f.write_text(json.dumps(UNIT, ensure_ascii=False) + "\n\n  \n", encoding="utf-8")
    assert len(nap_units(f)) == 1


def test_dong_hong_bao_loi_kem_so_dong(tmp_path):
    """Gán nhãn tay dễ sai cú pháp; báo lỗi phải chỉ đúng dòng để sửa nhanh."""
    f = tmp_path / "u.jsonl"
    f.write_text(json.dumps(UNIT, ensure_ascii=False) + "\n{không phải json}\n", encoding="utf-8")
    with pytest.raises(ValueError, match="dòng 2"):
        nap_units(f)


def test_nap_processes_tu_json_va_yaml(tmp_path):
    (tmp_path / "a.json").write_text(json.dumps(QUY_TRINH, ensure_ascii=False), encoding="utf-8")
    (tmp_path / "b.yaml").write_text(
        "process_id: QT-OP-01\ntitle: Mở thẻ\ndepartments: [Vận hành]\n"
        "purpose: Mở thẻ\nscope: Toàn hàng\nsteps:\n  - step_id: Bước 1\n    text: Nhận hồ sơ.\n",
        encoding="utf-8",
    )
    (tmp_path / "TEMPLATE.md").write_text("mẫu, không phải quy trình", encoding="utf-8")

    processes = nap_processes(tmp_path)
    assert {p.process_id for p in processes} == {"QT-IT-01", "QT-OP-01"}


def test_thu_muc_trong_tra_ve_rong(tmp_path):
    assert nap_processes(tmp_path) == []


def test_ghi_roi_nap_lai_khong_doi(tmp_path):
    f = tmp_path / "out.jsonl"
    unit = LegalUnitVersion.model_validate(UNIT)
    ghi_jsonl(f, [unit])
    assert nap_units(f) == [unit]


def test_nap_changes_validate_bang_pydantic(tmp_path):
    f = tmp_path / "c.jsonl"
    f.write_text(
        json.dumps(
            {
                "change_id": "C1",
                "source_document": "77/2025/TT-NHNN",
                "source_location": "Điều 5",
                "target_document": "50/2024/TT-NHNN",
                "change_type": "modify",
                "affected_article": "Điều 8",
                "affected_clause": "Khoản 5",
                "new_text": "nội dung mới",
                "effective": [{"effective_date": "2026-03-01", "applicable_subject": "all"}],
            },
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    changes = nap_changes(f)
    assert changes[0].effective[0].effective_date == date(2026, 3, 1)


def test_quy_trinh_sai_schema_bao_ten_file(tmp_path):
    (tmp_path / "hong.json").write_text('{"process_id": "X"}', encoding="utf-8")
    with pytest.raises(ValueError, match="hong.json"):
        nap_processes(tmp_path)


def test_giu_nguyen_doi_tuong_quy_trinh(tmp_path):
    (tmp_path / "a.json").write_text(json.dumps(QUY_TRINH, ensure_ascii=False), encoding="utf-8")
    assert nap_processes(tmp_path) == [InternalProcess.model_validate(QUY_TRINH)]
