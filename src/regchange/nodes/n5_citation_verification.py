"""Node 5 — Kiểm chứng trích dẫn: đối chiếu từng câu trích với văn bản đã hợp nhất.

Node **verification**: so khớp chuỗi bằng mã nguồn là chính, LLM chỉ là phương án dự phòng khi
không khớp, tối đa hai vòng. Trong lĩnh vực pháp chế, một kết luận đúng ngữ nghĩa nhưng không
truy xuất được căn cứ vẫn không dùng được, nên dòng nào không đạt `verified` sẽ bị giữ lại.

Ba trạng thái đầu ra có ý nghĩa khác nhau và không được gộp:

- `verified` — mọi trích dẫn khớp văn bản gốc.
- `unverified` — **kiểm được và thấy sai**: trích dẫn không có trong đơn vị được dẫn.
- `needs_manual` — **không kiểm được**: đơn vị được dẫn không tồn tại tại ngày đó.
"""

from datetime import date

from regchange.llm.router import LLMRouter, Sensitivity
from regchange.schemas import Citation, ImpactRecord, VerificationStatus
from regchange.storage.versioning import ALL, VersionStore
from regchange.textnorm import chuan_hoa_dau, khoa_so_khop
from regchange.units import unit_path

__all__ = ["chuan_hoa_dau", "khoa_so_khop", "verify_citations"]


def _noi_dung_duoc_dan(
    citation: Citation, store: VersionStore, on_date: date, subject: str
) -> str | None:
    """Nội dung của đơn vị mà trích dẫn trỏ tới, hoặc None nếu đơn vị không tồn tại tại ngày đó."""
    document = citation.document.split(" as amended")[0].strip()
    try:
        path = unit_path(document, citation.article, citation.clause, citation.point)
    except ValueError:
        return None
    unit = store.unit_at(path, on_date, subject)
    return unit.text if unit is not None else None


def verify_citations(
    record: ImpactRecord,
    store: VersionStore,
    on_date: date,
    subject: str = ALL,
    router: LLMRouter | None = None,
) -> ImpactRecord:
    khong_kiem_duoc = False
    sai = False

    for citation in record.citations:
        noi_dung = _noi_dung_duoc_dan(citation, store, on_date, subject)
        if noi_dung is None:
            khong_kiem_duoc = True
            continue
        if khoa_so_khop(citation.quote) in khoa_so_khop(noi_dung):
            continue
        if _llm_xac_nhan(citation, noi_dung, router):
            continue
        sai = True

    if sai:
        trang_thai = VerificationStatus.UNVERIFIED
    elif khong_kiem_duoc:
        trang_thai = VerificationStatus.NEEDS_MANUAL
    else:
        trang_thai = VerificationStatus.VERIFIED
    return record.model_copy(update={"verification_status": trang_thai})


def _llm_xac_nhan(citation: Citation, noi_dung: str, router: LLMRouter | None) -> bool:
    """Dự phòng: hỏi LLM xem câu trích có phải diễn đạt lại đúng nội dung không.

    Chỉ chạy khi so khớp chuỗi đã trượt, và chỉ một vòng — mục tiêu là cứu các trường hợp trích
    dẫn rút gọn hợp lệ, không phải nới lỏng tiêu chuẩn.
    """
    if router is None or not router.co_llm(Sensitivity.PUBLIC):
        return False
    prompt = (
        "Dưới đây là nội dung gốc của một điều khoản pháp luật và một câu được trích dẫn.\n"
        "Câu trích dẫn có phản ánh đúng nội dung gốc, không thêm nghĩa mới, không bịa không?\n"
        "Chỉ trả lời đúng một từ: CO hoặc KHONG.\n\n"
        f"NỘI DUNG GỐC:\n{noi_dung}\n\nCÂU TRÍCH DẪN:\n{citation.quote}\n"
    )
    tra_loi = router.complete(Sensitivity.PUBLIC, prompt, max_tokens=16).text.strip().upper()
    return tra_loi.startswith("CO")
