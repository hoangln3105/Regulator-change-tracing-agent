# Mẫu câu và cấu trúc văn bản sửa đổi — khảo sát từ TT 77/2025 và TT 50/2024

Nguồn: bản DOCX trên vbpl.vn, đã chuẩn hóa tại `data/processed/legal/*.txt`. Tài liệu này là đầu vào cho regex Node 1 (Change Extraction) và hướng dẫn gán nhãn tầng điều khoản. Cập nhật khi khảo sát thêm sự kiện khác.

## 1. Cấu trúc văn bản gốc (TT 50/2024)

```
[Bảng đầu]  cơ quan | quốc hiệu ; "Số: 50/2024/TT-NHNN" | "Hà Nội, ngày 31 tháng 10 năm 2024"
THÔNG TƯ / <tên văn bản>
Căn cứ ... (nhiều dòng)                    ← bỏ qua khi xây đồ thị dẫn chiếu
Chương I / <TÊN CHƯƠNG>
Mục 2. <TÊN MỤC>                            ← có thể xuống dòng mềm giữa tên
Điều N. <Tiêu đề>
<đoạn dẫn không đánh số>                   ← vd. Điều 8 có câu dẫn trước khoản 1
k. <Khoản>
x) <Điểm>                                   ← a, b, c, d, đ, e, g, h, i, k, l, m, n, o, p, q, r, s, t, u, v, x, y
(i) <Tiết>                                  ← cấp dưới điểm, vd. "điểm b (iv) khoản 1 Điều 20"
[Bảng cuối] Nơi nhận | THỐNG ĐỐC
PHỤ LỤC 0x / <TÊN> (Ban hành kèm theo ...) + bảng + "Ghi chú:"
```

- Thứ bậc: Chương → Mục → Điều → Khoản → Điểm → Tiết. `unit_path` chỉ cần Điều/Khoản/Điểm(/Tiết); Chương/Mục là ngữ cảnh.
- Khoản có thể mang hậu tố chữ: `1a` (bổ sung bởi văn bản sửa đổi). Điều cũng có thể có dạng `Điều 8a`.
- Điểm dùng bảng chữ cái tiếng Việt, có `đ` sau `d`, không có `f, j, w, z`.

## 2. Hiệu lực trong văn bản gốc cũng không đồng nhất

TT 50/2024 Điều 22: hiệu lực chung 01/01/2025, nhưng một số đơn vị có mốc riêng:

| Đơn vị | Hiệu lực |
|---|---|
| Điểm b khoản 1 Điều 4; điểm d khoản 9 Điều 7; khoản 3, khoản 4 Điều 8 | 01/07/2025 |
| Điểm b khoản 1 Điều 10 | 01/01/2026 |
| Điểm c khoản 5 Điều 11; điểm c khoản 7 Điều 11; điểm b (iv) khoản 1 Điều 20 | 01/07/2026 |

→ Node 2 phải gán `effective_from` **theo từng đơn vị** ngay cả cho phiên bản 1 của văn bản gốc, không lấy ngày hiệu lực chung của văn bản.

Điều 22 khoản 5–6 còn có **hết hiệu lực** (TT 35/2016, TT 35/2018) và **bãi bỏ** (Điều 25 TT 09/2020) — ứng viên cho sự kiện loại "bãi bỏ" trong golden set.

## 3. Mẫu câu sửa đổi trong TT 77/2025

Có hai dạng tổ chức:

**Dạng A — Điều gom nhiều thay đổi**, tiêu đề chung, mỗi khoản là một lệnh:
```
Điều 4. Sửa đổi, bổ sung một số điểm, khoản của Điều 7
1. Sửa đổi, bổ sung điểm c khoản 3 Điều 7 như sau:
“c) ... ”.
2. Sửa đổi, bổ sung điểm g khoản 6 Điều 7 như sau:
“g) ...;”.
```

**Dạng B — tiêu đề Điều chính là lệnh**, nội dung trích dẫn ngay sau, có thể không có "như sau":
```
Điều 2. Bổ sung khoản 11 Điều 2
“11. ...
a) ...
e) ...”.
```

### Các lệnh gặp được

| Lệnh | Ví dụ | `change_type` | Ghi chú |
|---|---|---|---|
| Sửa đổi, bổ sung điểm X khoản Y Điều Z | "Sửa đổi, bổ sung điểm a khoản 1 Điều 10 như sau:" | modify | |
| Sửa đổi, bổ sung khoản Y Điều Z | "Sửa đổi, bổ sung khoản 5 Điều 8 như sau:" | modify | thay toàn bộ khoản kể cả các điểm con |
| Sửa đổi, bổ sung Điều Z | "Điều 8. Sửa đổi, bổ sung Điều 21" | modify | thay toàn bộ Điều, nội dung bắt đầu bằng "Điều 21. <tiêu đề>" |
| Bổ sung điểm X khoản Y Điều Z | "Bổ sung điểm d khoản 1 Điều 1 như sau:" | add | |
| Bổ sung khoản Y Điều Z | "Điều 2. Bổ sung khoản 11 Điều 2" | add | khoản nối tiếp cuối |
| Bổ sung khoản Ya vào sau khoản Y Điều Z | "Bổ sung khoản 1a vào sau khoản 1 Điều 8 như sau:" | add | cần ghi vị trí chèn |
| Thay thế Phụ lục ... bằng Phụ lục ... | "Thay thế Phụ lục số 01, 02, 04 ban hành kèm theo Thông tư số 50/2024/TT-NHNN bằng Phụ lục số 01, 02, 04 đính kèm Thông tư này." | replace | **một câu → nhiều thay đổi**; nội dung mới nằm ở phần phụ lục sau chữ ký, gồm bảng |
| Bãi bỏ ... | *(không có trong TT 77; có ở TT 50 Điều 22 khoản 6)* | repeal | cần sự kiện khác để kiểm |

Một lệnh có thể chứa nhiều đích ("điểm b khoản 1 Điều 4, điểm d khoản 9 Điều 7, khoản 3 và khoản 4 Điều 8") — parser phải tách thành nhiều bản ghi.

### Ranh giới nội dung mới

- Mở bằng `“` (U+201C) ở đầu đoạn đầu tiên, đóng bằng `”` (U+201D) + `.` hoặc `;` ở cuối đoạn cuối: `”.` / `;”.` / `”;`.
- Nội dung trích dẫn **trải nhiều đoạn**, bên trong có khoản/điểm/tiết riêng (vd. `(i)`, `(ii)`) — không được hiểu nhầm đánh số bên trong là lệnh mới của văn bản sửa đổi.
- Dấu nháy là nháy cong; cần kiểm cả nháy thẳng `"` khi gặp văn bản khác.

### Những Điều không phải lệnh sửa đổi

- `Điều 11. Trách nhiệm tổ chức thực hiện` — bỏ qua.
- `Điều 12. Điều khoản thi hành` — **nguồn của ngày hiệu lực**, phải phân tích riêng.

## 4. Hiệu lực trong TT 77/2025 — 3 mốc, không phải 2

```
1. ... hiệu lực thi hành kể từ ngày 01 tháng 3 năm 2026, trừ trường hợp quy định tại khoản 2, khoản 3 Điều này.
2. Đối với các đơn vị cung cấp dịch vụ thanh toán trực tuyến cho cả khách hàng cá nhân và tổ chức,
   thời gian áp dụng các quy định tại Điều 3, Điều 10 Thông tư này kể từ ngày 01 tháng 7 năm 2026.
3. Đối với các đơn vị chỉ cung cấp dịch vụ thanh toán trực tuyến cho khách hàng tổ chức (...),
   thời gian áp dụng các quy định tại Điều 3, Điều 10 Thông tư này kể từ ngày 01 tháng 10 năm 2026.
```

- Ngoại lệ dẫn chiếu **Điều của chính TT 77** ("Điều 3, Điều 10 Thông tư này"), không phải Điều của TT 50 → phải ánh xạ ngược: TT 77 Điều 3 = điểm a khoản 3 Điều 3 TT 50; TT 77 Điều 10 = Phụ lục 01, 02, 04.
- Mốc khác nhau theo **loại đơn vị áp dụng**, không theo ngày cố định cho mọi đối tượng. Ví dụ bản ghi:

```json
"effective": [
  {"effective_date": "2026-03-01", "applicable_subject": "all"},
  {"effective_date": "2026-07-01", "applicable_subject": "don_vi_ca_nhan_va_to_chuc"},
  {"effective_date": "2026-10-01", "applicable_subject": "don_vi_chi_to_chuc"}
]
```

  Ngữ nghĩa: mốc của đối tượng cụ thể ghi đè mốc `all`. Cần ghi rõ quy ước này trong hướng dẫn gán nhãn.
- **Đề xuất (Mục 1) đang ghi "hai mốc hiệu lực khác nhau" — thực tế là ba.** Cần sửa đề xuất.

## 5. Thống kê thay đổi trong TT 77/2025

| Điều TT 77 | Đích trong TT 50 | Số thay đổi | Loại |
|---|---|---|---|
| 1 | Điều 1: điểm d khoản 1 (add), khoản 2 (modify) | 2 | add, modify |
| 2 | Điều 2: khoản 11 | 1 | add |
| 3 | Điều 3: điểm a khoản 3 | 1 | modify (mốc riêng) |
| 4 | Điều 7: điểm c khoản 3, điểm g khoản 6, điểm b khoản 8 | 3 | modify |
| 5 | Điều 8: khoản 1a, khoản 4, khoản 5 | 3 | add, modify, modify |
| 6 | Điều 10: điểm a khoản 1, điểm d khoản 1, khoản 2 | 3 | modify |
| 7 | Điều 11: điểm c khoản 5, khoản 8, khoản 9 | 3 | modify |
| 8 | Điều 21 (toàn bộ) | 1 | modify |
| 9 | Điều 23: khoản 1a | 1 | add |
| 10 | Phụ lục 01, 02, 04 | 3 | replace (mốc riêng) |
| **Tổng** | | **21** | |

Không có thay đổi loại bãi bỏ.

## 6. Lưu ý khi chuẩn hóa và so khớp

- Phụ lục trong TT 77 ghi "Thông tư số      /2025/TT-NHNN ngày ... tháng ... năm 2025" (để trống số) — không dùng phần này để lấy số hiệu.
- Đoạn văn có xuống dòng mềm (tiêu đề phụ lục, tên Mục) — loader giữ `\n`, parser tự quyết.
- NFC không thống nhất được kiểu bỏ dấu "hoà"/"hòa", "thuỷ"/"thủy" — Node 5 cần chuẩn hóa vị trí dấu thanh trước khi so khớp chuỗi.

## 7. Số khoản có thể không nằm trong văn bản (phát hiện 19/11/2026)

Trong TT 50/2024, **một số khoản là danh sách tự đánh số của Word**: số "1.", "2." nằm trong định nghĩa đánh số của file DOCX, không nằm trong `paragraph.text`. Hệ quả:

- `data/processed/legal/*.txt` **thiếu hoàn toàn số khoản của Điều 2 và Điều 11**. Không dùng `.txt` làm nguồn gán nhãn hay làm nguồn trích dẫn — dùng `*.units.jsonl` do `scripts/ingest_documents.py` sinh ra, ở đó số khoản đã được phục hồi.
- Hai danh sách khác cấp pháp lý có thể cùng ở `ilvl 0` nhưng khác `w:numId`. Trong Điều 11: `numId` 14 là danh sách **khoản**, còn `numId` 15 là danh sách **điểm của khoản 3** (SMS OTP, Voice OTP, Email OTP, Thẻ ma trận OTP, Token OTP). Chứng cứ: giữa các mục `numId` 15 có một đoạn ghi chữ tường minh "đ) Soft OTP …".
- Vì vậy quy tắc phục hồi là: **danh sách đầu tiên gặp trong một Điều (khi chưa vào khoản nào) là danh sách khoản; mọi danh sách khác là danh sách điểm.** Chỉ xét `ilvl` sẽ đếm điểm thành khoản và đẩy số khoản của Điều 11 từ 11 lên 16.
- Cách kiểm chứng đã dùng: đối chiếu với chính trích dẫn của TT 77 — "điểm c khoản 5 Điều 11" phải là "Giải pháp phát hiện tấn công giả mạo thông tin sinh trắc học…", "khoản 9 Điều 11" phải là "Hình thức xác nhận bằng chữ ký điện tử an toàn…", và "Bổ sung khoản 11 Điều 2" ⇒ Điều 2 có đúng 10 khoản. Cả ba đều khớp sau khi sửa (`tests/test_parser.py`).
- Lỗi này cũng làm Điều 7 bị tách vụn thành 39 khoản (thực tế 10) trước khi sửa, vì các điểm đánh số tự động bị đọc thành khoản.

**Lệnh sửa đổi trong TT 77 thì đánh số bằng chữ tường minh** ("1. Sửa đổi, bổ sung điểm c khoản 3 Điều 7 như sau:"), nên Node 1 không gặp vấn đề này. Nhưng các văn bản khác thêm vào golden set phải kiểm lại, vì đây là đặc tính của từng file DOCX chứ không phải của loại văn bản.
