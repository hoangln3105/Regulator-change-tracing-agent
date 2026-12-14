"""Node 3 — Xác định phạm vi tác động: lọc tập quy trình có khả năng liên quan.

Node **retrieval-based**: tìm kiếm là chính, LLM chỉ xác nhận lại tập nhỏ đã lọc. Mục đích là
giới hạn số cặp (điều khoản × quy trình) mà Node 4 — bước dùng mô hình lớn — phải xử lý.

Prompt của node này chứa **nội dung quy trình nội bộ**, nên mọi lời gọi đi qua nhánh `INTERNAL`
của router, không bao giờ qua nhánh công khai.
"""

import logging

from regchange.llm import prompts
from regchange.llm.router import LLMRouter, Sensitivity
from regchange.retrieval.bm25 import BM25Index, van_ban_quy_trinh
from regchange.schemas import ChangeRecord

log = logging.getLogger(__name__)


def van_ban_truy_van(change: ChangeRecord) -> str:
    """Chuỗi truy vấn cho BM25: vị trí điều khoản cộng nội dung mới."""
    vi_tri = " ".join(
        p for p in (change.affected_article, change.affected_clause, change.affected_point) if p
    )
    return f"{vi_tri}\n{change.new_text or ''}".strip()


def retrieve_candidates(
    change: ChangeRecord,
    index: BM25Index,
    k: int = 5,
    router: LLMRouter | None = None,
) -> list[str]:
    """`process_id` các quy trình có khả năng bị ảnh hưởng, đã được LLM xác nhận nếu có cấu hình.

    Không có LLM thì trả thẳng top-k của BM25 — đó cũng là cấu hình dùng cho ablation.
    """
    ung_vien = index.search(van_ban_truy_van(change), k=k)
    if router is None or not router.co_llm(Sensitivity.INTERNAL):
        return ung_vien

    giu_lai = []
    for process_id in ung_vien:
        process = index.get(process_id)
        if process is None:
            continue
        prompt = prompts.dung(
            "n3_confirm",
            dieu_khoan=van_ban_truy_van(change),
            quy_trinh=van_ban_quy_trinh(process),
        )
        tra_loi = router.complete(Sensitivity.INTERNAL, prompt, max_tokens=16).text
        if tra_loi.strip().upper().startswith("CO"):
            giu_lai.append(process_id)
    return giu_lai
