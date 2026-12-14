from pathlib import Path

import docx
import pytest

from regchange.ingestion.loader import load_docx, normalize, to_plain_text

RAW = Path("data/raw/legal")


def test_normalize_nfc_and_spaces():
    decomposed = "Đi" + "e" + chr(0x302) + chr(0x300) + "u 8"  # "ề" = e + mũ + huyền
    assert decomposed != "Điều 8"
    assert normalize(decomposed) == "Điều 8"
    assert normalize("  khoản" + chr(0xA0) + " 5 	 Điều 8 ") == "khoản 5 Điều 8"
    assert normalize("PHỤ LỤC 01\n  PHÂN LOẠI\n\n") == "PHỤ LỤC 01\nPHÂN LOẠI"


def test_load_docx_keeps_order_and_merged_cells(tmp_path):
    d = docx.Document()
    d.add_paragraph("Điều 1. Phạm vi")
    t = d.add_table(rows=2, cols=2)
    t.cell(0, 0).merge(t.cell(0, 1)).text = "Gộp"
    t.cell(1, 0).text = "a"
    t.cell(1, 1).text = "b"
    d.add_paragraph("   ")
    d.add_paragraph("1. Khoản một")
    path = tmp_path / "x.docx"
    d.save(path)

    blocks = load_docx(path)
    assert [b.kind for b in blocks] == ["paragraph", "table", "paragraph"]
    assert blocks[1].rows == [["Gộp"], ["a", "b"]]
    assert "Gộp\na | b\n" in to_plain_text(blocks)


@pytest.mark.skipif(not (RAW / "50_2024_TT-NHNN.docx").exists(), reason="chưa có dữ liệu thật")
def test_giu_cap_danh_so_tu_dong_cua_word():
    """Khoản của Điều 11 TT 50 là danh sách Word tự đánh số: text không chứa "1.", nên phải
    giữ lại cấp danh sách, nếu không parser mất toàn bộ số khoản của Điều 2 và Điều 11."""
    blocks = load_docx(RAW / "50_2024_TT-NHNN.docx")
    i = next(
        i for i, b in enumerate(blocks) if b.kind == "paragraph" and b.text.startswith("Điều 11.")
    )
    first_clause = blocks[i + 1]
    assert first_clause.num_level == 0
    assert not first_clause.text.startswith("1.")


@pytest.mark.skipif(not (RAW / "77_2025_TT-NHNN.docx").exists(), reason="chưa có dữ liệu thật")
def test_real_documents_article_counts():
    for doc_id, n_articles in [("50_2024_TT-NHNN", 24), ("77_2025_TT-NHNN", 12)]:
        blocks = load_docx(RAW / f"{doc_id}.docx")
        heads = [b for b in blocks if b.kind == "paragraph" and b.text.startswith("Điều ")]
        # Chỉ đếm tiêu đề Điều của chính văn bản (không tính "Điều 21. ..." trong nội dung trích).
        own = [b for b in heads if not b.text.startswith("“")]
        assert len(own) >= n_articles
