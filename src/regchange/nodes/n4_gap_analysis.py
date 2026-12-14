"""Node 4 — Gap Analysis: xác định đoạn quy trình không còn phù hợp và đề xuất điều chỉnh.

Node **LLM-agent**, bước duy nhất dùng mô hình quy mô lớn. Một lời gọi cho một cặp
(điều khoản × quy trình).

Node này **không** tự gán `verified` cho kết quả của mình: trạng thái khởi đầu luôn là `pending`,
việc xác nhận trích dẫn thuộc về Node 5. Đó là lý do hai node được tách ra — để bước kiểm chứng
độc lập với bước sinh nội dung.
"""

import logging

from pydantic import ValidationError

from regchange.llm import prompts
from regchange.llm.parsing import doc_json
from regchange.llm.router import LLMRouter, Sensitivity
from regchange.retrieval.bm25 import van_ban_quy_trinh
from regchange.schemas import ChangeRecord, Citation, ImpactLevel, ImpactRecord, InternalProcess

log = logging.getLogger(__name__)


def _vi_tri(change: ChangeRecord) -> str:
    return " ".join(
        p for p in (change.affected_article, change.affected_clause, change.affected_point) if p
    )


def analyse_gap(
    change: ChangeRecord, process: InternalProcess, router: LLMRouter
) -> ImpactRecord | None:
    """Phân tích một cặp. Trả về None khi LLM không cho ra kết quả dùng được.

    Trả None thay vì ném lỗi: một cặp hỏng không được làm đổ cả sự kiện, và số cặp hỏng chính là
    một chỉ số cần báo cáo trong phân tích lỗi.
    """
    prompt = prompts.dung(
        "n4_gap_analysis",
        van_ban=f"{change.target_document} (sửa đổi bởi {change.source_document})",
        vi_tri=_vi_tri(change),
        dieu_khoan=change.new_text or "(điều khoản bị bãi bỏ)",
        quy_trinh=van_ban_quy_trinh(process),
    )
    # Bước duy nhất trong toàn bộ pipeline dùng mô hình quy mô lớn.
    du_lieu = doc_json(router.complete(Sensitivity.INTERNAL, prompt, large=True).text)
    if du_lieu is None:
        return None

    try:
        muc_do = ImpactLevel(du_lieu.get("impact_level", "none"))
    except ValueError:
        log.warning("impact_level lạ: %r", du_lieu.get("impact_level"))
        return None

    citations = [
        Citation(
            document=change.target_document,
            article=c.get("article") or change.affected_article,
            clause=c.get("clause"),
            point=c.get("point"),
            quote=c.get("quote", ""),
        )
        for c in du_lieu.get("citations", [])
        if c.get("quote")
    ]

    try:
        return ImpactRecord(
            impact_id=f"{change.change_id}__{process.process_id}",
            change_id=change.change_id,
            process_id=process.process_id,
            affected_section=du_lieu.get("affected_section") or "",
            impact_level=muc_do,
            gap_description=du_lieu.get("gap_description", ""),
            # Schema cấm dòng "không ảnh hưởng" mang đề xuất hành động.
            recommended_action=(
                "" if muc_do is ImpactLevel.NONE else du_lieu.get("recommended_action", "")
            ),
            responsible_department=du_lieu.get("responsible_department") or process.departments,
            # Hạn là mốc hiệu lực **sớm nhất**: bộ phận nghiệp vụ phải kịp mốc đầu tiên.
            deadline=min(p.effective_date for p in change.effective),
            citations=citations,
            confidence=float(du_lieu.get("confidence", 0.0)),
        )
    except (ValidationError, ValueError, TypeError) as e:
        log.warning("kết quả Node 4 không hợp lệ cho %s: %s", process.process_id, e)
        return None
