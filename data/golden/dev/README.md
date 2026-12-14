# Golden set — tập dev (TT 77/2025 sửa TT 50/2024)

## Tầng 1 — nhãn thay đổi

`tt77_changes.yaml` (bản gốc, sửa tay) → `tt77_changes.jsonl` (sinh bởi `scripts/build_golden.py`).

21 bản ghi, phủ toàn bộ 19 câu lệnh sửa đổi của TT 77: `modify` 14, `add` 4, `replace` 3.
Bốn bản ghi mang ba mốc hiệu lực (01/3, 01/7, 01/10/2026) theo TT 77 Điều 12 khoản 2–3:
`TT77_2025_D3_K3_Da`, `TT77_2025_PL01`, `TT77_2025_PL02`, `TT77_2025_PL04`.

Điều 11 (trách nhiệm tổ chức thực hiện) và Điều 12 (điều khoản thi hành) của TT 77 không
sinh bản ghi: Điều 11 không phải lệnh sửa đổi, Điều 12 là nguồn của trường `effective`.

## Tầng 2 — nhãn cặp

8 thay đổi × 10 quy trình = 80 cặp, ghi trong `pairs.jsonl` bởi `scripts/label_pairs.py`.
Danh sách 8 id: `selected_changes.txt`.

### Tiêu chí chọn 8 thay đổi

| Tiêu chí | Thỏa bởi |
|---|---|
| Phủ cả ba `change_type` có trong TT 77 | `modify` (6 bản ghi), `add` (`D8_K1a`), `replace` (`PL02`) |
| Có mốc hiệu lực riêng (ba mốc) | `D3_K3_Da`, `PL02` |
| Có thay đổi ở cấp Điều toàn bộ | `D21` |
| Có thay đổi ở cấp điểm | `D7_K3_Dc`, `D7_K6_Dg`, `D3_K3_Da` |
| Tác động nghiệp vụ rõ (patterns mục 1) | `D8_K5` cấm ghi nhớ mã khóa bí mật, `D8_K1a` cấm hạ phiên bản ứng dụng |

Không chọn hết 21 × 10 = 210 cặp vì giới hạn thời gian; 80 cặp là mẫu có chủ đích chứ không
phải mẫu ngẫu nhiên, và báo cáo phải nêu điều đó khi diễn giải con số.

## Quy trình nội bộ

`data/processes/` — 10 quy trình **mô phỏng**, không phải quy trình thật của tổ chức nào
(đề xuất mục 8 xếp quy trình nội bộ thật vào diện dữ liệu nhạy cảm).

### Xuất xứ các bước

Đã khảo sát: **không ngân hàng nào công bố SOP nghiệp vụ nội bộ.** Thứ các ngân hàng Việt Nam
công bố là *Quy chế quản trị nội bộ* (quản trị công ty), không dùng được cho bài toán này.

Vì vậy các bước được **chép từ tài liệu công khai mô tả đúng thao tác thật**, không tự nghĩ ra.
Trường `sources` của mỗi file ghi tài liệu kèm vị trí (trang hoặc số điều); `tests/test_processes.py`
chặn file không dẫn nguồn. Ba lớp nguồn đã dùng:

| Nguồn | Dùng cho | Vai trò |
|---|---|---|
| Eximbank, *Tài liệu hướng dẫn sử dụng Online Banking Khách hàng doanh nghiệp* (174 trang) | `QT-CN-02`, `QT-DN-01`, `QT-DN-02`, `QT-IT-02` | Mô tả thao tác thật theo định dạng "Bước N:" |
| Vietcombank, *Điều khoản và điều kiện sử dụng dịch vụ Ngân hàng điện tử* (bản KHCN hiệu lực 20/04/2026 và bản KHDN) | `QT-CN-01`, `QT-CN-02`, `QT-CN-03`, `QT-IT-02` | Thuật ngữ và ràng buộc vận hành thật |
| OWASP MASVS / MASTG / MAS Checklist | `QT-IT-01` | Chính bộ yêu cầu mà TT 50 Điều 7 khoản 3 điểm c dẫn chiếu |
| APQC Process Classification Framework — Banking PCF v7.2.2 | `QT-NS-01`, `QT-MS-01`, `QT-HC-01` | Khung phân loại để chọn quy trình hỗ trợ làm mẫu âm |

Điểm quan trọng về phương pháp: sổ tay Eximbank và Điều khoản Vietcombank được viết **không
biết gì về TT 77/2025**. Chỗ nào chúng va với quy định mới thì đó là va chạm có thật, không
phải do người soạn dữ liệu dựng ra. Đây là điều mà phiên bản đầu của bộ quy trình (soạn bằng
cách đọc TT 77 rồi viết ngược ra) không có.

### Thống kê đối chiếu với thực tế

Đo trên sổ tay Eximbank: 60 luồng quy trình, 258 bước được đánh số, trung bình 4,3 bước mỗi
quy trình, phân bố 2–8 bước (phổ biến nhất là 3 và 5 bước).

Bộ 10 quy trình ở đây: trung bình 5,5 bước, phân bố 5–6 bước. **Lệch về phía dài hơn và đều
hơn thực tế.** Quy trình dài hơn nghĩa là nhiều chỗ để tác động rơi vào, nên bài toán dễ hơn
một chút so với thực tế. Ghi vào mục hạn chế.

### Mẫu âm

Trong 10 quy trình có 3 **mẫu âm** không thuộc phạm vi TT 50 (tuyển dụng, mua sắm, công tác
phí) — thiếu mẫu âm thì precision của Node 3 luôn bằng 1 và vô nghĩa. `QT-MS-01` là mẫu âm
khó: nó nhắc "máy chủ", "thiết bị mạng" — đúng những danh từ ở TT 50 Điều 4 và Điều 5 — nhưng
không phải hoạt động cung ứng dịch vụ trực tuyến.

## Độ đồng thuận

Không đo được intra-annotator agreement: phép đo cần khoảng cách ~2 tuần giữa hai lần gán,
thời gian còn lại không đủ. Ghi vào mục hạn chế của báo cáo. Công cụ (`label_pairs.py
--gan-lai`, `scripts/agreement.py`, `src/regchange/evaluation/agreement.py`) giữ nguyên
trong repo để thực hiện sau.
