"""LLM-as-judge: chấm xem một kết luận có trung thành với điều khoản được dẫn không.

Nhận thẳng một `LLMClient` chứ không nhận router, vì mục 10 đề xuất yêu cầu giám khảo **khác cả
kiến trúc lẫn nhà cung cấp** với mô hình sinh. Truyền router vào sẽ khiến cùng một mô hình vừa
sinh vừa tự chấm — đúng kiểu thiên lệch mà yêu cầu đó muốn tránh.

Giám khảo không thay cho chấm tay: mục 10 yêu cầu chấm tay ngẫu nhiên 20% mẫu và báo cáo mức độ
đồng thuận giữa người và mô hình.
"""

import logging
from dataclasses import dataclass

from regchange.llm.client import LLMClient
from regchange.llm.parsing import doc_json
from regchange.schemas import ImpactRecord

log = logging.getLogger(__name__)

_PROMPT = """Bạn là người thẩm định độc lập. Dưới đây là nội dung một điều khoản pháp luật và một
kết luận rà soát tuân thủ dựa trên điều khoản đó.

NỘI DUNG ĐIỀU KHOẢN
{dieu_khoan}

KẾT LUẬN CẦN THẨM ĐỊNH
Khoảng trống: {gap}
Đề xuất: {de_xuat}
Đoạn trích được dẫn: "{trich_dan}"

Kết luận trên có hoàn toàn dựa trên nội dung điều khoản không? Trả lời "faithful": false nếu kết
luận thêm nghĩa mới, suy đoán, hoặc dẫn sai đoạn trích.

TRẢ VỀ ĐÚNG MỘT OBJECT JSON:
{{"faithful": true, "ly_do": "<một câu>"}}
"""


@dataclass(frozen=True)
class DiemGiamKhao:
    faithful: bool
    ly_do: str


class LLMJudge:
    def __init__(self, client: LLMClient) -> None:
        self._client = client

    def cham(self, record: ImpactRecord, noi_dung_dieu_khoan: str) -> DiemGiamKhao | None:
        """None khi giám khảo không trả về phán quyết đọc được — không đoán thay nó."""
        prompt = _PROMPT.format(
            dieu_khoan=noi_dung_dieu_khoan,
            gap=record.gap_description,
            de_xuat=record.recommended_action or "(không có)",
            trich_dan=record.citations[0].quote if record.citations else "",
        )
        du_lieu = doc_json(self._client.complete(prompt, max_tokens=512).text)
        if du_lieu is None or not isinstance(du_lieu.get("faithful"), bool):
            log.warning("giám khảo không cho phán quyết đọc được cho %s", record.impact_id)
            return None
        return DiemGiamKhao(faithful=du_lieu["faithful"], ly_do=str(du_lieu.get("ly_do", "")))
