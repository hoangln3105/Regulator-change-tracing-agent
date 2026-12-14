# Hướng dẫn gán nhãn

Dùng để gán nhãn golden set của RegChange-Agent. Hai tầng nhãn: **tầng 1** là điều khoản thay đổi (`ChangeRecord`), **tầng 2** là cặp điều khoản × quy trình (`impact_level`). Nguồn mẫu câu và ví dụ thật: [legal-text-patterns.md](legal-text-patterns.md). JSON Schema của từng bản ghi: `docs/schemas/*.schema.json`.

**Người gán nhãn:** một người (tác giả đồ án). Không có người gán nhãn thứ hai.

**Về độ đồng thuận:** kế hoạch ban đầu là tự gán lại 30 cặp sau ~2 tuần (intra-annotator agreement, đo bằng Cohen's kappa). Thời gian còn lại không đủ cho khoảng cách 2 tuần đó, nên **phép đo này không thực hiện** và được ghi thẳng vào mục hạn chế của báo cáo. Công cụ (`--gan-lai`, `agreement.py`) vẫn giữ trong repo để làm sau. Mỗi dòng nhãn vẫn ghi ngày gán.

## Gán nhãn bằng gì

| Việc | Công cụ | Lệnh |
|---|---|---|
| Tầng 1 — 21 thay đổi | Soạn YAML trong trình soạn thảo | `cp docs/templates/tt77_changes.yaml data/golden/dev/` |
| ↳ tra TT 50 đã có chỗ đó chưa | | `uv run python scripts/tra_tt50.py "Điều 8" "Khoản 5"` |
| ↳ kiểm tra giữa chừng | | `uv run python scripts/build_golden.py --check` |
| ↳ dịch sang JSONL khi xong | | `uv run python scripts/build_golden.py` |
| Tầng 2 — 80 cặp, cách A | Điền bảng CSV | `uv run python scripts/pairs_form.py --xuat` |
| ↳ nhập bảng đã điền | | `uv run python scripts/pairs_form.py --nhap` |
| Tầng 2 — 80 cặp, cách B | Công cụ hỏi–đáp trên terminal | `uv run python scripts/label_pairs.py` |
| ↳ gán lại 30 cặp sau ~2 tuần (ngoài phạm vi) | | `uv run python scripts/label_pairs.py --gan-lai 30` |
| ↳ tính kappa | | `uv run python scripts/agreement.py` |
| Kiểm tra toàn bộ nhãn | | `uv run pytest tests/test_golden.py tests/test_processes.py -v` |

**Vì sao tầng 1 dùng YAML chứ không gõ thẳng JSONL:** `new_text` là đoạn trích nguyên văn nhiều dòng. Viết tay vào JSON nghĩa là tự escape `\n` và dấu nháy cho từng bản ghi — đúng chỗ dễ sai nhất, mà sai thì Node 5 đang chấm độ chính xác trích dẫn trên một chuẩn sai. YAML có block scalar (`|-`) nên dán thẳng được, và `build_golden.py` đối chiếu từng `new_text` với văn bản nguồn trước khi ghi.

**Vì sao tầng 2 không gõ tay JSONL:** 80 dòng × 6 trường, và `must_change` phải chỉ ra bước có thật trong đúng quy trình đó. Gõ tay là sai, mà sai ở đây thì mọi con số trong báo cáo đều dựa trên một chuẩn sai.

**Hai cách gán, chọn một:**

| | Cách A — điền bảng | Cách B — hỏi–đáp |
|---|---|---|
| Thao tác | Mở `pairs_form.csv` trong Excel, điền cột `muc_do` (1/2/3) | Chạy script, bấm phím cho từng cặp |
| Nhanh hơn ở | Loạt cặp `none` — kéo thả cả cột một lúc | Cặp phải cân nhắc kỹ |
| Nội dung điều khoản | Đọc ở `pairs_form_doc.md` sinh kèm | Script tự in ra cạnh quy trình |
| Lúc bắt lỗi | Khi chạy `--nhap`; sai một dòng là không ghi dòng nào | Ngay lúc trả lời |
| Lưu | Chạy `--nhap` mới ghi | Ghi ngay sau mỗi câu trả lời |

Cách A nhanh hơn trên tổng thể vì phần lớn trong 80 cặp là `none` theo thiết kế. Với nhãn `none`, để trống cột `ly_do` thì script tự điền — nhãn `none` chỉ có đúng một điều để nói, bắt gõ 60 lần là mời người gán gõ bừa. Nhãn `must_change` và `review` vẫn bắt buộc ghi lý do thật, và `must_change` vẫn bắt buộc chỉ ra bước có thật trong đúng quy trình đó.

Trộn hai cách trong cùng một buổi thì **không an toàn**: cách B ghi thẳng vào `pairs.jsonl`, còn `--nhap` ghi đè cả file. Làm xong cách nào thì theo cách đó đến hết.

---

## Tầng 1 — Nhãn thay đổi (`ChangeRecord`)

Một bản ghi cho **một thay đổi tác động lên một đơn vị của văn bản gốc**. Soạn trong `data/golden/dev/tt77_changes.yaml` (mẫu: `docs/templates/tt77_changes.yaml`); `scripts/build_golden.py` dịch sang `tt77_changes.jsonl`. **Không sửa tay file `.jsonl`** — nó là kết quả dịch, chạy lại script là ghi đè.

Ba trường `source_document`, `target_document`, `effective` khai một lần ở khối `defaults`, bản ghi nào khác thì ghi đè tại chỗ. Mốc hiệu lực có tên gọi tắt: `chung` (01/03/2026 cho mọi đối tượng) và `ba_moc` (thêm 01/07/2026 và 01/10/2026).

### `change_type` — chọn theo lệnh trong văn bản sửa đổi, không theo kết quả

| Giá trị | Khi nào | Ví dụ thật trong TT 77/2025 |
|---|---|---|
| `modify` | Đơn vị **đã tồn tại** trong văn bản gốc, bị thay nội dung | "Sửa đổi, bổ sung khoản 5 Điều 8 như sau:" |
| `add` | Đơn vị **chưa tồn tại**, được thêm vào | "Bổ sung khoản 1a vào sau khoản 1 Điều 8 như sau:" |
| `repeal` | Bãi bỏ, không có nội dung mới. **`new_text` phải là `null`** | TT 77 không có ca nào; xem TT 50 Điều 22 khoản 6 |
| `replace` | Thay thế toàn bộ một phụ lục / biểu mẫu | "Thay thế Phụ lục số 01, 02, 04 … bằng Phụ lục số 01, 02, 04 đính kèm Thông tư này." |

**Lưu ý cái bẫy thường gặp:** câu lệnh tiếng Việt luôn mở đầu bằng "Sửa đổi, **bổ sung**…" kể cả khi thực chất là `modify`. Đừng chọn `add` chỉ vì thấy chữ "bổ sung". Quy tắc quyết định: **đơn vị đích đã có trong TT 50 chưa?** Có → `modify`. Chưa → `add`.

### Một lệnh, nhiều bản ghi

Khi một câu lệnh nhắm nhiều đích, tách thành **nhiều dòng**, mỗi đơn vị một dòng:

- "điểm b khoản 1 Điều 4, điểm d khoản 9 Điều 7, khoản 3 và khoản 4 Điều 8" → 4 bản ghi.
- "Thay thế Phụ lục số 01, 02, 04" → 3 bản ghi `replace`.

Cả 4 (hoặc 3) bản ghi dùng **cùng** `source_location`, vì chúng đến từ cùng một câu lệnh.

### `affected_article` / `affected_clause` / `affected_point`

Ghi đơn vị **sâu nhất** mà lệnh nhắm tới, dùng đúng dạng chữ như trong văn bản:

- "Sửa đổi, bổ sung điểm c khoản 3 Điều 7" → `affected_article: "Điều 7"`, `affected_clause: "Khoản 3"`, `affected_point: "Điểm c"`
- "Sửa đổi, bổ sung Điều 21" (toàn bộ Điều) → chỉ `affected_article: "Điều 21"`, hai trường còn lại `null`
- Phụ lục → `affected_article: "Phụ lục số 01"`, hai trường còn lại `null`

Schema đã chặn: có `affected_point` thì bắt buộc có `affected_clause`.

### `new_text` — ranh giới nội dung mới

Chép **nguyên văn** phần trong cặp nháy cong, từ `data/processed/legal/77_2025_TT-NHNN.txt`:

- Mở bằng `“` (U+201C), đóng bằng `”` (U+201D) kèm `.` hoặc `;` — các dạng gặp được: `”.` / `;”.` / `”;`
- **Không** chép cặp nháy vào `new_text`
- Nội dung trải nhiều đoạn thì giữ cả, ngăn bằng `\n`
- Đánh số **bên trong** nội dung mới (vd. `a)`, `(i)`) là phần của nội dung, **không phải** lệnh sửa đổi mới
- `repeal` → `new_text: null`. Mọi loại khác bắt buộc có `new_text` (schema sẽ báo lỗi nếu thiếu)

### `effective` — mốc hiệu lực

Mặc định cho TT 77: `[{"effective_date": "2026-03-01", "applicable_subject": "all"}]`.

Ngoại lệ: thay đổi thuộc **TT 77 Điều 3** (→ điểm a khoản 3 Điều 3 TT 50) và **TT 77 Điều 10** (→ Phụ lục 01, 02, 04) mang cả ba mốc:

```json
"effective": [
  {"effective_date": "2026-03-01", "applicable_subject": "all"},
  {"effective_date": "2026-07-01", "applicable_subject": "don_vi_ca_nhan_va_to_chuc"},
  {"effective_date": "2026-10-01", "applicable_subject": "don_vi_chi_to_chuc"}
]
```

**Quy ước ngữ nghĩa:** mốc của đối tượng cụ thể **ghi đè** mốc `all`. Nghĩa là đơn vị chỉ phục vụ khách hàng tổ chức áp dụng từ 01/10/2026, không phải từ 01/03/2026. Khi Node 2 và `storage/versioning.py` truy vấn, chúng phải áp dụng đúng quy ước này.

Mỗi `applicable_subject` chỉ được xuất hiện một lần trong một bản ghi (schema đã chặn).

### `change_id` và `source_location`

- `change_id`: `TT77_2025_<đích>`, vd. `TT77_2025_D8_K5`, `TT77_2025_D8_K1a`, `TT77_2025_PL01`. Phải duy nhất trong file.
- `source_location`: vị trí **câu lệnh** trong TT 77, vd. `Điều 5, Khoản 3`. Nếu tiêu đề Điều chính là lệnh (dạng B trong patterns mục 3) thì ghi `Điều 2`.

---

## Tầng 2 — Nhãn cặp điều khoản × quy trình (`impact_level`)

Một dòng cho **một cặp** (`change_id`, `process_id`). File: `data/golden/dev/pairs.jsonl`, ghi bởi `scripts/label_pairs.py`.

Trước khi gán, ghi 8 `change_id` đã chọn vào `data/golden/dev/selected_changes.txt` (mỗi dòng một id) — công cụ đọc file đó để biết cần gán những cặp nào.

### Phép thử quyết định

Đọc nội dung mới của điều khoản, rồi đọc toàn bộ quy trình, và trả lời một câu:

> **Có phải sửa chữ trong file quy trình này không?**

| Trả lời | Nhãn | Nghĩa |
|---|---|---|
| Có — chỉ ra được bước/câu cụ thể phải sửa hoặc phải thêm | `must_change` | Quy trình có nội dung trái quy định mới, hoặc thiếu việc mà quy định mới bắt buộc |
| Không biết nếu không hỏi thêm người làm nghiệp vụ | `review` | Quy trình thuộc phạm vi điều chỉnh của điều khoản nhưng chưa đủ căn cứ kết luận |
| Không | `none` | Điều khoản không điều chỉnh hoạt động nào trong quy trình |

Phép thử này tồn tại để lần gán lại sau 2 tuần cho cùng kết quả. Nếu thấy mình do dự giữa hai nhãn, chọn nhãn **nhẹ hơn** (`review` thay vì `must_change`, `none` thay vì `review`) và ghi lý do.

### Các trường

- `change_id`, `process_id`
- `impact_level`
- `affected_section`: danh sách chỗ bị ảnh hưởng, vd. `["Bước 4"]`. Với `none` phải để rỗng; với `must_change` bắt buộc có ít nhất một giá trị — schema chặn, đúng theo phép thử ở trên.

  Giá trị hợp lệ gồm `step_id` của quy trình **và** hai mục văn bản `"Mục đích"`, `"Phạm vi"`. Lý do có hai mục này: khi quy định mới **mở rộng diện áp dụng**, chỗ phải sửa là câu phạm vi của quy trình chứ không bước nào sai cả. Ép một thiếu sót như thế vào một `step_id` gần đúng làm hỏng chính cái chuẩn mà Node 4 bị chấm — hệ thống chỉ đúng chỗ sẽ bị tính là sai. Ca thật đã gặp: `TT77_2025_D8_K1a` × `QT-IT-01`, khoản 1a điểm a buộc đánh giá định kỳ các phiên bản *đang lưu hành*, trong khi phạm vi quy trình chỉ dừng ở *trước khi phát hành*.

  Trong bảng CSV, cột `buoc` ngăn cách bằng `,` hoặc `;` (lý do thường chứa dấu phẩy nên `;` tiện hơn), và tên mục nhận cả khi gõ thiếu dấu: `pham vi` → `Phạm vi`.
- `reason`: một câu, ghi **căn cứ cụ thể** chứ không ghi chung ("Bước 4 cho phép ghi nhớ mật khẩu, trái khoản 5 Điều 8 mới"), không viết "có liên quan đến bảo mật".
- `annotated_on`: ngày gán nhãn, định dạng `YYYY-MM-DD` (công cụ tự điền).
- `round`: `1` cho lần gán đầu, `2` cho lần gán lại. Lẫn hai vòng vào một file là lúc kappa so dữ liệu với chính nó, nên `tests/test_golden.py` chặn sẵn.

### Chọn 8 thay đổi đại diện

Không gán hết 21 × 10 = 210 cặp. Chọn 8 `change_id` rồi gán đủ 10 quy trình cho mỗi cái = 80 cặp. Tiêu chí chọn, ghi lại vào `data/golden/dev/README.md`:

1. Phủ cả ba `change_type` có trong TT 77: `modify`, `add`, `replace`
2. Có ít nhất 1 thay đổi mang **mốc hiệu lực riêng** (Điều 3 hoặc Điều 10 của TT 77)
3. Có ít nhất 1 thay đổi ở cấp **Điều toàn bộ** (Điều 21) và 1 ở cấp **điểm**
4. Ưu tiên các thay đổi mà `legal-text-patterns.md` mục 1 nêu là có tác động nghiệp vụ rõ: cấm ghi nhớ mật khẩu, cấm hạ phiên bản ứng dụng, chặn giao dịch khi có lỗ hổng mức cao

Gán **đủ 10 quy trình** cho mỗi thay đổi đã chọn, kể cả quy trình chắc chắn `none`. Nhãn `none` là mẫu âm, cần cho precision — bỏ chúng đi thì không đo được precision.

---

## Ca khó đã biết

| Ca | Xử lý |
|---|---|
| "Thay thế Phụ lục 01, 02, 04" — nội dung mới nằm **sau phần chữ ký**, dạng bảng | 3 bản ghi `replace`; `new_text` lấy từ phần phụ lục cuối văn bản, không lấy từ câu lệnh |
| Phụ lục TT 77 ghi "Thông tư số ___/2025/TT-NHNN" bỏ trống số | Không dùng phần này để lấy số hiệu văn bản |
| "Bổ sung khoản 1a **vào sau** khoản 1 Điều 8" | `add`; vị trí chèn ghi vào `reason`/ghi chú, vì `ChangeRecord` không có trường vị trí |
| TT 77 Điều 12 khoản 2–3 dẫn chiếu "Điều 3, Điều 10 **Thông tư này**" | Ánh xạ ngược sang đích trong TT 50 trước khi gán `effective`: TT 77 Điều 3 → điểm a khoản 3 Điều 3 TT 50; TT 77 Điều 10 → Phụ lục 01, 02, 04 |
| `Điều 11. Trách nhiệm tổ chức thực hiện` | Không phải lệnh sửa đổi — bỏ qua, không tạo bản ghi |
| `Điều 12. Điều khoản thi hành` | Không tạo bản ghi; đây là **nguồn của `effective`** cho các bản ghi khác |
| Dấu thanh không thống nhất ("hoà"/"hòa") | Chép nguyên văn như trong `.txt`; việc chuẩn hóa là của Node 5, không phải của người gán nhãn |

---

## Quy ước file và kiểm tra

| File | Ai ghi | Sửa tay? |
|---|---|---|
| `data/golden/dev/tt77_changes.yaml` | người gán nhãn | có — đây là bản gốc của tầng 1 |
| `data/golden/dev/tt77_changes.jsonl` | `build_golden.py` | **không** — là kết quả dịch |
| `data/golden/dev/selected_changes.txt` | người gán nhãn | có |
| `data/golden/dev/pairs_form.csv` | `pairs_form.py --xuat`, rồi người gán điền | có — đây là bản gốc nếu dùng cách A |
| `data/golden/dev/pairs_form_doc.md` | `pairs_form.py --xuat` | **không** — là bản tra cứu sinh lại được |
| `data/golden/dev/pairs.jsonl` | `label_pairs.py` hoặc `pairs_form.py --nhap` | chỉ khi cần sửa một nhãn đã gán |
| `data/golden/dev/pairs_round2.jsonl` | `label_pairs.py --gan-lai` | **không** |

- Sau mỗi buổi gán nhãn, chạy `uv run pytest tests/test_golden.py tests/test_processes.py -v`. Các test này đọc thẳng file nhãn thật và **bỏ qua** khi file chưa có, nên chạy được ở bất cứ giai đoạn nào. Nhãn không validate được thì chưa tính là xong.
- Commit sau mỗi buổi. Nhãn là đóng góp số 1 của đồ án, mất là không làm lại được.

Những gì các test đó bắt được, ngoài lỗi cú pháp: `modify` trỏ tới đơn vị chưa có trong TT 50 (hoặc `add` trỏ tới đơn vị đã có) — tức là đã sập cái bẫy "Sửa đổi, **bổ sung**"; `new_text` chép lệch nguyên văn; `affected_section` trỏ tới bước không tồn tại; cặp bị gán hai lần; và bộ nhãn thiếu hẳn một mức ảnh hưởng.
