"""Tìm kiếm BM25 trên kho quy trình nội bộ — bước lọc sớm của Node 3.

Lọc sớm bằng tìm kiếm rẻ trước, rồi mới để LLM xác nhận tập nhỏ: với mỗi điều khoản thay đổi,
số cặp (điều khoản × quy trình) cần LLM xử lý giảm từ toàn kho xuống còn k.

BM25 khớp theo từ nên rất hợp với văn bản pháp luật — số hiệu Điều/Khoản, tên biểu mẫu và thuật
ngữ nghiệp vụ cần khớp chính xác, đúng như mục 8 đề xuất nêu.
"""

import re
from collections.abc import Callable, Sequence

from rank_bm25 import BM25Okapi

from regchange.schemas import InternalProcess

_TU = re.compile(r"[0-9a-zà-ỹđ]+", re.IGNORECASE)


def tach_tu(text: str) -> list[str]:
    """Tách từ đơn giản, không phụ thuộc thư viện nặng.

    Dùng `underthesea.word_tokenize` sẽ gộp được từ ghép tiếng Việt ("mã khóa bí mật") và nên
    thử ở bước tinh chỉnh; mặc định giữ bản nhẹ để chạy test nhanh và không ràng buộc Node 3 vào
    một bộ tách từ cụ thể — truyền `tokenizer` khác vào `BM25Index` là đổi được.
    """
    return [t.lower() for t in _TU.findall(text)]


def van_ban_quy_trinh(process: InternalProcess) -> str:
    """Gộp các trường đáng tìm kiếm của một quy trình.

    Gồm cả tiêu đề và mục đích chứ không chỉ các bước: một điều khoản có thể liên quan tới phạm
    vi của quy trình mà không khớp chữ nào trong bước nào.
    """
    return "\n".join(
        [
            process.title,
            process.purpose,
            process.scope,
            *(s.text for s in process.steps),
            *process.departments,
        ]
    )


class BM25Index:
    def __init__(
        self,
        processes: Sequence[InternalProcess],
        tokenizer: Callable[[str], list[str]] = tach_tu,
    ) -> None:
        self._ids = [p.process_id for p in processes]
        self._theo_id = {p.process_id: p for p in processes}
        self._tokenizer = tokenizer
        corpus = [tokenizer(van_ban_quy_trinh(p)) for p in processes]
        self._bm25 = BM25Okapi(corpus) if corpus else None

    def get(self, process_id: str) -> InternalProcess | None:
        """Quy trình đầy đủ theo id — Node 3 cần để dựng prompt xác nhận."""
        return self._theo_id.get(process_id)

    def search(self, query: str, k: int) -> list[str]:
        """`k` id quy trình điểm cao nhất, giảm dần. Kho rỗng trả về rỗng."""
        if self._bm25 is None:
            return []
        diem = self._bm25.get_scores(self._tokenizer(query))
        thu_tu = sorted(range(len(self._ids)), key=lambda i: diem[i], reverse=True)
        return [self._ids[i] for i in thu_tu[:k]]

    def scores(self, query: str) -> dict[str, float]:
        """Điểm của mọi quy trình — dùng khi cần ngưỡng thay vì top-k cố định."""
        if self._bm25 is None:
            return {}
        diem = self._bm25.get_scores(self._tokenizer(query))
        return dict(zip(self._ids, (float(d) for d in diem), strict=True))
