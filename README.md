# RegChange-Agent

Agentic workflow phân tích tác động thay đổi văn bản pháp quy NHNN lên quy trình nội bộ ngân hàng. Đề xuất chi tiết: [docs/De-xuat-RegChange-Agent.md](docs/De-xuat-RegChange-Agent.md).

## Cài đặt

Yêu cầu: [uv](https://docs.astral.sh/uv/), Docker. Python 3.13 được uv tự tải (3.12 trở xuống lỗi đọc `.pth` khi đường dẫn có ký tự tiếng Việt trên Windows).

```bash
uv sync                      # lõi + dev, đúng phiên bản trong uv.lock
uv sync --group ml           # + sentence-transformers/torch (bge-m3, rerank)
uv sync --group eval         # + ragas
cp .env.example .env
docker compose up -d         # PostgreSQL 17 + pgvector 0.8.0, cổng 5434
```

Trên Windows nên đặt biến môi trường `PYTHONUTF8=1` để in/đọc tiếng Việt không lỗi cp1252.

Thêm thư viện bằng `uv add <tên>` (hoặc `--group ml|eval|dev`), không dùng `pip install`, để `uv.lock` luôn khớp. Commit cả `pyproject.toml` và `uv.lock`.

## Chạy

```bash
uv run python scripts/ingest_documents.py    # DOCX → .txt + .blocks.jsonl + .units.jsonl
uv run python scripts/export_schemas.py      # JSON Schema cho prompt và validate
uv run pytest -q                             # toàn bộ test
uv run python scripts/run_event.py --config m2   # cần data/golden/ và data/processes/
uv run python scripts/run_ablation.py            # B0 / M1 / M2 trên cùng dữ liệu
```

Gán nhãn golden set — xem [docs/annotation-guideline.md](docs/annotation-guideline.md):

```bash
uv run python scripts/tra_tt50.py "Điều 8" "Khoản 5"   # TT 50 đã có chỗ đó chưa → add hay modify
uv run python scripts/build_golden.py --check    # tầng 1: validate YAML + đối chiếu nguyên văn
uv run python scripts/build_golden.py            # tầng 1: YAML → JSONL
uv run python scripts/label_pairs.py             # tầng 2: gán nhãn cặp trên terminal
uv run python scripts/label_pairs.py --gan-lai 30   # gán lại sau ~2 tuần
uv run python scripts/agreement.py               # Cohen's kappa giữa hai vòng
uv run pytest tests/test_golden.py tests/test_processes.py -v   # kiểm tra nhãn thật
```

Không có `LLM_API_KEY` trong `.env` thì router chạy ở chế độ chỉ dùng quy tắc: Node 1, 2 và 5 vẫn
hoạt động, Node 3 trả thẳng top-k của BM25, Node 4 không chạy.

## Cấu trúc thư mục

```
.
├── docs/
│   ├── De-xuat-RegChange-Agent.md   # Đề xuất đề tài
│   ├── annotation-guideline.md      # Quy tắc gán nhãn golden set
│   ├── templates/                   # Mẫu điền sẵn: nhãn tầng 1, quy trình mô phỏng
│   ├── report/                      # Báo cáo đồ án
│   └── slides/                      # Slide bảo vệ
├── data/
│   ├── raw/legal/                   # Văn bản NHNN gốc (kèm nguồn + ngày thu thập)
│   ├── processed/legal/             # `.txt` để đọc; `.units.jsonl` là bản dùng để gán nhãn
│   │                                #   (số khoản của Điều 2 và 11 chỉ có trong .units.jsonl)
│   ├── processes/                   # 30–50 quy trình nội bộ mô phỏng
│   ├── golden/
│   │   ├── dev/                     # 3–5 sự kiện dùng chỉnh prompt
│   │   └── test/                    # 7–10 sự kiện, khóa, chỉ chạy 1 lần/cấu hình
│   ├── qa/                          # Câu hỏi hỏi–đáp theo ngày hiệu lực
│   └── external/                    # TVPL, Zalo Legal, VLegal-Bench (không commit)
├── src/regchange/
│   ├── config.py                    # đọc .env
│   ├── units.py                     # dạng unit_path, dùng chung parser ↔ Node 2
│   ├── dataio.py                    # nạp/ghi JSONL + quy trình, validate kèm số dòng
│   ├── schemas/                     # change.py, impact.py — schema JSON giữa các node
│   ├── app/render.py                # phiếu tác động → HTML tĩnh
│   ├── ingestion/                   # loader, parser Điều/Khoản, crawler (phạm vi mở rộng)
│   ├── nodes/
│   │   ├── n1_change_extraction.py  # LLM-assisted: regex + LLM khi quy tắc không khớp
│   │   ├── n2_consolidation.py      # Deterministic: hợp nhất + ngày hiệu lực
│   │   ├── n3_impact_retrieval.py   # Retrieval-based: hybrid + rerank + LLM xác nhận
│   │   ├── n4_gap_analysis.py       # LLM-agent: phân tích khoảng trống
│   │   └── n5_citation_verification.py  # Verification: so khớp chuỗi, LLM fallback
│   ├── retrieval/                   # bm25, vector (bge-m3), hybrid, rerank
│   ├── storage/                     # PostgreSQL + pgvector, kho phiên bản theo ngày hiệu lực
│   ├── llm/                         # router theo mức độ nhạy cảm dữ liệu, client, prompts/
│   ├── workflow/                    # LangGraph: state, graph (map-reduce theo điều khoản)
│   ├── baselines/                   # B0 (RAG một lượt), B1 (một agent)
│   └── evaluation/                  # metrics, LLM-as-judge, phân tích lỗi lan truyền
├── app/                             # Giao diện phê duyệt tối giản
├── experiments/
│   ├── configs/                     # b0, b1, m1, m2 (.yaml)
│   ├── runs/                        # Kết quả chạy (không commit)
│   └── notebooks/                   # Phân tích kết quả
├── scripts/                         # ingest_documents, export_schemas, run_event, run_ablation
├── tests/
└── db/                              # Script khởi tạo / migration CSDL
```
