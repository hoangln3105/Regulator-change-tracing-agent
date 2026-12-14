from datetime import date

import pytest
from pydantic import ValidationError

from regchange.schemas import (
    ChangeRecord,
    ImpactRecord,
    InternalProcess,
    LegalUnitVersion,
    VerificationStatus,
)

CHANGE = {
    "change_id": "TT77_2025_Dieu8_Khoan5",
    "source_document": "77/2025/TT-NHNN",
    "source_location": "Điều 5, Khoản 3",
    "target_document": "50/2024/TT-NHNN",
    "change_type": "modify",
    "affected_article": "Điều 8",
    "affected_clause": "Khoản 5",
    "new_text": "...",
    "effective": [{"effective_date": "2026-03-01"}],
}

IMPACT = {
    "impact_id": "IMP-001",
    "change_id": "TT77_2025_Dieu8_Khoan5",
    "process_id": "QT-IT-03",
    "affected_section": "Bước 4",
    "impact_level": "must_change",
    "gap_description": "Quy trình cho phép ghi nhớ mật khẩu",
    "recommended_action": "Loại bỏ tùy chọn ghi nhớ mật khẩu",
    "responsible_department": ["Công nghệ thông tin", "Sản phẩm"],
    "deadline": "2026-03-01",
    "citations": [
        {
            "document": "50/2024/TT-NHNN as amended by 77/2025/TT-NHNN",
            "article": "Điều 8",
            "clause": "Khoản 5",
            "quote": "...",
        }
    ],
    "confidence": 0.86,
}


def test_change_from_proposal_example():
    c = ChangeRecord.model_validate(CHANGE)
    assert c.effective[0].applicable_subject == "all"


def test_change_with_two_effective_dates():
    c = ChangeRecord.model_validate(
        CHANGE
        | {
            "effective": [
                {"effective_date": "2026-03-01"},
                {"effective_date": "2026-10-01", "applicable_subject": "don_vi_chi_to_chuc"},
            ]
        }
    )
    assert len(c.effective) == 2


def test_change_duplicate_subject_rejected():
    with pytest.raises(ValidationError):
        ChangeRecord.model_validate(
            CHANGE
            | {"effective": [{"effective_date": "2026-03-01"}, {"effective_date": "2026-10-01"}]}
        )


def test_repeal_must_not_have_new_text():
    with pytest.raises(ValidationError):
        ChangeRecord.model_validate(CHANGE | {"change_type": "repeal"})
    ChangeRecord.model_validate(CHANGE | {"change_type": "repeal", "new_text": None})


def test_modify_requires_new_text():
    with pytest.raises(ValidationError):
        ChangeRecord.model_validate(CHANGE | {"new_text": None})


def test_point_requires_clause():
    with pytest.raises(ValidationError):
        ChangeRecord.model_validate(CHANGE | {"affected_clause": None, "affected_point": "Điểm a"})


def test_impact_from_proposal_example():
    i = ImpactRecord.model_validate(IMPACT)
    assert i.verification_status is VerificationStatus.PENDING
    assert not i.is_ready_for_review
    assert ImpactRecord.model_validate(
        IMPACT | {"verification_status": "verified"}
    ).is_ready_for_review


def test_impact_requires_citation():
    with pytest.raises(ValidationError):
        ImpactRecord.model_validate(IMPACT | {"citations": []})


def test_impact_confidence_range():
    with pytest.raises(ValidationError):
        ImpactRecord.model_validate(IMPACT | {"confidence": 1.2})


def test_legal_unit_effective_range():
    base = {
        "unit_path": "50/2024/TT-NHNN/D8/K5",
        "document": "50/2024/TT-NHNN",
        "level": "clause",
        "article": "Điều 8",
        "clause": "Khoản 5",
        "text": "...",
        "version": 1,
        "effective_from": date(2025, 1, 1),
        "effective_to": date(2026, 3, 1),
        "introduced_by": "50/2024/TT-NHNN",
    }
    LegalUnitVersion.model_validate(base)
    with pytest.raises(ValidationError):
        LegalUnitVersion.model_validate(base | {"effective_to": date(2024, 1, 1)})
    with pytest.raises(ValidationError):
        LegalUnitVersion.model_validate(base | {"clause": None})


def test_process_unique_steps():
    p = {
        "process_id": "QT-IT-03",
        "title": "Đăng nhập Mobile Banking",
        "departments": ["Công nghệ thông tin"],
        "purpose": "...",
        "scope": "...",
        "steps": [{"step_id": "Bước 1", "text": "..."}, {"step_id": "Bước 1", "text": "..."}],
    }
    with pytest.raises(ValidationError):
        InternalProcess.model_validate(p)
