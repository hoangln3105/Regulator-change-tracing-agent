# Đề xuất đề tài tốt nghiệp: Agentic Workflow phân tích tác động thay đổi văn bản pháp quy ngân hàng

*(RegChange-Agent)*

## Tóm tắt

Đề tài đề xuất xây dựng RegChange-Agent, một agentic workflow — kết hợp các LLM-agent suy luận ngữ nghĩa với các node xử lý xác định bằng mã nguồn — có nhiệm vụ theo dõi các thông tư sửa đổi do Ngân hàng Nhà nước (NHNN) ban hành. Khi phát hiện một văn bản sửa đổi, hệ thống tạo ra một phiếu tác động sơ bộ để bộ phận pháp chế xem xét, trong đó nêu rõ điều khoản nào thay đổi, quy trình nội bộ nào có khả năng cần điều chỉnh, nội dung đề xuất sửa và thời hạn hiệu lực; mỗi kết luận đều kèm trích dẫn Điều/Khoản để người xem xét kiểm chứng trước khi quyết định. Ngoài chế độ vận hành chủ động này, chuyên viên pháp chế có thể tra cứu hệ thống như một trợ lý nghiệp vụ, với câu trả lời luôn căn cứ trên văn bản đang có hiệu lực tại thời điểm hỏi.

Đóng góp khoa học chính của đề tài là một workflow phân tích tác động có kiểm chứng trích dẫn, cùng một đánh giá thực nghiệm có đo lường so sánh agentic workflow với RAG một lượt, một agent đơn và quy trình xử lý thủ công, trên một tập sự kiện sửa đổi thật của NHNN. Giả thuyết kiểm định không phải "kiến trúc nhiều node luôn chính xác hơn RAG một lượt trong mọi trường hợp", mà là: đối với bài toán phân tích tác động thay đổi văn bản pháp quy, một agentic workflow có bước kiểm chứng độc lập giúp cải thiện khả năng truy vết, độ chính xác trích dẫn và khả năng phát hiện lỗi so với RAG một lượt, đổi lại chi phí độ trễ và token cao hơn. Thông tư 50/2024/TT-NHNN và Thông tư 77/2025/TT-NHNN được sử dụng làm case study chính vì có nhiều loại thay đổi, nhiều bộ phận bị ảnh hưởng và nhiều mốc hiệu lực. Ngoài case study này, đề tài xây dựng một tập kiểm thử nhỏ gồm 10–15 sự kiện sửa đổi thật khác của NHNN hoặc lĩnh vực ngân hàng/thanh toán để đánh giá định lượng khả năng phát hiện thay đổi, truy xuất quy trình liên quan, kiểm chứng trích dẫn và so sánh ablation.

## 1. Đặt vấn đề

Mỗi thông tư sửa đổi do NHNN ban hành đòi hỏi các ngân hàng phải rà soát lại quy trình nghiệp vụ, sản phẩm và hệ thống công nghệ thông tin trong một khoảng thời gian ngắn. Công việc này hiện chủ yếu được thực hiện thủ công.

**Minh họa thực tế.** Thông tư 77/2025/TT-NHNN, ban hành ngày 31/12/2025 và có hiệu lực từ 01/03/2026, sửa đổi nhiều điều khoản của Thông tư 50/2024/TT-NHNN. Các thay đổi liên quan đến cả khía cạnh nghiệp vụ lẫn kỹ thuật: cấm hạ phiên bản ứng dụng Mobile Banking, chặn giao dịch khi phát hiện lỗ hổng bảo mật mức cao, và loại bỏ chức năng ghi nhớ mật khẩu đăng nhập. Đối với các đơn vị chỉ phục vụ khách hàng tổ chức, một số điều khoản áp dụng muộn hơn, từ ngày 01/10/2026. Một văn bản sửa đổi duy nhất như vậy đã kéo theo trách nhiệm xử lý của ít nhất bốn bộ phận nghiệp vụ và tồn tại hai mốc hiệu lực khác nhau.

**Quy trình xử lý hiện hành.** Bộ phận pháp chế theo dõi công báo, đọc văn bản sửa đổi, tự đối chiếu với văn bản gốc, rồi phát hành công văn nội bộ để các bộ phận liên quan tự rà soát quy trình của mình. Cách làm này bộc lộ năm hạn chế:

| Ký hiệu | Hạn chế | Hệ quả |
|---|---|---|
| V1 | Phát hiện văn bản mới chậm trễ, phụ thuộc vào người theo dõi | Rút ngắn thời gian chuẩn bị trước ngày hiệu lực |
| V2 | Văn bản sửa đổi được viết theo hình thức dẫn chiếu (ví dụ "sửa khoản 5 Điều 8 như sau"), đòi hỏi tự đối chiếu với văn bản gốc | Tốn thời gian xử lý, dễ hiểu sai nội dung đang có hiệu lực |
| V3 | Một điều khoản có thể ảnh hưởng đến nhiều bộ phận, trong khi mỗi bộ phận chỉ tự rà soát phạm vi của mình | Dễ bỏ sót quy trình liên quan, không ai nắm được bức tranh tổng thể |
| V4 | Công văn có nội dung dài, bộ phận nghiệp vụ khó xác định phần việc và thời hạn cụ thể của mình | Chậm triển khai, phát sinh nhiều lượt trao đổi lại với bộ phận pháp chế |
| V5 | Thiếu liên kết tường minh giữa quy định và quy trình đã được điều chỉnh | Khó khăn trong việc giải trình khi kiểm toán hoặc thanh tra |

Các giải pháp chatbot pháp luật hiện có giải quyết được một phần của V2 — trả lời câu hỏi về nội dung luật — nhưng không liên kết quy định với tài liệu quy trình nội bộ của ngân hàng. Do đó, các hạn chế V1, V3, V4 và V5 vẫn chưa được xử lý.

## 2. Đối tượng người dùng

Người dùng chính của hệ thống là chuyên viên pháp chế/tuân thủ; hai nhóm còn lại tiếp nhận kết quả đầu ra từ họ.

| Nhóm người dùng | Nhu cầu | Hạn chế tương ứng |
|---|---|---|
| Chuyên viên pháp chế/tuân thủ (người dùng chính) | Theo dõi văn bản mới, xác định phần việc phát sinh, phân công cho các bộ phận | V1, V2, V3 |
| Trưởng bộ phận nghiệp vụ, công nghệ thông tin, an toàn thông tin | Nắm rõ nội dung cần sửa và thời hạn hoàn thành | V4 |
| Kiểm toán nội bộ | Có căn cứ chứng minh việc rà soát đã được thực hiện đầy đủ | V5 |

Phạm vi ngoài đề tài: khách hàng cá nhân của ngân hàng — hệ thống không đóng vai trò chatbot tư vấn khách hàng.

## 3. Giải pháp đề xuất

Mỗi hạn chế nêu tại Mục 1 được một thành phần của hệ thống xử lý; kết quả cuối cùng là một phiếu tác động mà người duyệt chỉ cần xác nhận hoặc điều chỉnh.

| Hạn chế | Cách xử lý hiện hành | Chức năng của hệ thống | Kết quả người dùng nhận được |
|---|---|---|---|
| V1 — Phát hiện chậm | Theo dõi công báo thủ công | Bộ theo dõi kiểm tra vbpl.vn hằng ngày và tự động kích hoạt phân tích khi có văn bản NHNN mới | Thông báo được gửi trong ngày văn bản được đăng |
| V2 — Đối chiếu văn bản thủ công | Đọc song song bản sửa đổi và bản gốc | Node 1 (Change Extraction) tách các thay đổi; Node 2 (Consolidation) hợp nhất thành bản văn bản thống nhất kèm ngày hiệu lực | Bản hợp nhất với phần thay đổi được đánh dấu |
| V3 — Bỏ sót quy trình | Mỗi bộ phận tự rà soát độc lập | Node 3 (Impact Retrieval) quét toàn bộ kho quy trình; Node 4 (Gap Analysis) xác định đoạn nội dung không còn phù hợp | Danh sách quy trình bị ảnh hưởng kèm căn cứ |
| V4 — Không rõ phần việc | Công văn chung cho nhiều bộ phận | Phiếu tác động được tách theo từng bộ phận, mỗi dòng có thời hạn riêng | Mỗi bộ phận nhận đúng phần việc của mình |
| V5 — Thiếu liên kết truy vết | Lưu trữ qua email, tài liệu rời rạc | Node 5 (Citation Verification) kiểm chứng trích dẫn; mọi bước xử lý và quyết định phê duyệt được ghi nhật ký | Hồ sơ truy vết từ quy định đến quy trình và người phê duyệt |

Một nguyên tắc thiết kế cần nhấn mạnh: hệ thống không tự động sửa đổi quy trình hay hệ thống công nghệ thông tin. Vai trò của hệ thống giới hạn ở việc đọc, đối chiếu và rà soát; quyết định thực thi vẫn thuộc về con người.

## 4. Vận hành và trải nghiệm người dùng

Hệ thống không chỉ vận hành ở chế độ hỏi–đáp. Luồng xử lý chính mang tính chủ động: khi có thông tư mới, hệ thống tự động phân tích và gửi thông báo. Kênh trò chuyện đóng vai trò bổ sung, phục vụ việc tra cứu thêm, làm rõ nội dung hoặc chạy thử.

**Minh họa quy trình sử dụng, với trường hợp Thông tư 77/2025:**

1. Vào buổi sáng ngày làm việc kế tiếp sau khi Thông tư 77/2025 được đăng công báo, chuyên viên pháp chế mở ứng dụng và thấy thông báo mới: "Có thông tư mới sửa đổi Thông tư 50/2024, 5 quy trình bị ảnh hưởng, hiệu lực từ 01/03/2026", kèm đường dẫn đến phiếu tác động.
2. Chuyên viên mở màn hình phê duyệt và xem xét từng dòng. Mỗi dòng đều có trích dẫn và căn cứ; bấm vào trích dẫn sẽ hiển thị đúng đoạn văn bản tương ứng.
3. Với các dòng chưa rõ, chuyên viên có thể đặt câu hỏi trực tiếp trong khung trò chuyện, ví dụ: "Vì sao quy trình QT-CS-04 không bị ảnh hưởng?"
4. Chuyên viên phê duyệt, chỉnh sửa hoặc loại bỏ từng dòng; phiếu tác động sau đó được tách và gửi đến các bộ phận liên quan (công nghệ thông tin, sản phẩm, vận hành, an toàn thông tin).
5. Toàn bộ thao tác được ghi nhật ký để phục vụ tra cứu kiểm toán về sau.

**Nguyên tắc phê duyệt.** Người phê duyệt một dòng trong phiếu tác động không được đồng thời là người đã đề xuất nội dung sửa đổi cho chính dòng đó. Trường hợp chuyên viên pháp chế trực tiếp soạn thảo phương án sửa quy trình, người phê duyệt cuối cùng phải là trưởng bộ phận nghiệp vụ liên quan hoặc một chuyên viên pháp chế khác. Hệ thống không cho phép một cá nhân vừa đề xuất vừa tự phê duyệt nội dung do chính mình tạo ra.

**Ví dụ phiếu tác động cho Thông tư 77/2025** (quy trình nội bộ trong ví dụ là dữ liệu mô phỏng; trích dẫn sẽ được kiểm chứng lại khi xây dựng tập dữ liệu chuẩn):

| Nội dung thay đổi | Quy trình liên quan (mô phỏng) | Căn cứ liên quan | Nội dung cần điều chỉnh | Bộ phận phụ trách | Thời hạn hiệu lực |
|---|---|---|---|---|---|
| Khoản 5 Điều 8 Thông tư 50 (sửa bởi Thông tư 77): không cho phép ghi nhớ mã khóa bí mật truy cập, trừ trường hợp ngoại lệ | QT-IT-03 — Đăng nhập Mobile Banking | Bước 4 của quy trình cho phép khách hàng chọn "ghi nhớ mật khẩu" | Loại bỏ tùy chọn này | Công nghệ thông tin, Sản phẩm | 01/03/2026 |
| Yêu cầu kích hoạt trên thiết bị mới phải dùng phiên bản ứng dụng mới nhất, không cho phép hạ phiên bản | QT-IT-07 — Phát hành phiên bản ứng dụng | Quy trình hiện chưa có bước kiểm soát hạ phiên bản | Bổ sung cơ chế kiểm soát hạ phiên bản | Công nghệ thông tin | 01/03/2026 |
| Thiết bị đã root/jailbreak hoặc mở khóa bootloader | QT-VH-02 — Kiểm soát thiết bị khách hàng | Danh mục thiết bị bị chặn còn thiếu tiêu chí bootloader | Bổ sung loại thiết bị vào danh mục | Công nghệ thông tin, Vận hành | 01/03/2026 |
| Lỗ hổng bảo mật mức cao hoặc nghiêm trọng: yêu cầu kiểm tra và tạm dừng hoặc kiểm soát giao dịch | QT-ATTT-05 — Xử lý sự cố bảo mật | Quy trình hiện chỉ dừng ở vá lỗi, chưa có bước tạm dừng giao dịch | Bổ sung bước tạm dừng giao dịch | An toàn thông tin | 01/03/2026 |
| Đơn vị chỉ phục vụ khách hàng tổ chức: một số điều khoản áp dụng theo mốc hiệu lực riêng | QT-PC-01 — Kế hoạch tuân thủ | Kế hoạch hiện đang áp dụng một mốc hiệu lực chung | Bổ sung mốc hiệu lực riêng cho khối khách hàng tổ chức | Pháp chế | 01/10/2026 |

**Kênh sử dụng.** Ứng dụng web bao gồm màn hình phê duyệt phiếu tác động, khung trò chuyện và một trung tâm thông báo trong ứng dụng để hiển thị các sự kiện mới. Tính năng phân tích văn bản dự thảo cho phép bộ phận pháp chế đánh giá trước tác động ngay trong giai đoạn NHNN lấy ý kiến, trước khi văn bản được ban hành chính thức.

## 5. Phát biểu bài toán, mục tiêu và phạm vi

**Phát biểu bài toán.** Cho một văn bản sửa đổi (ví dụ Thông tư 77/2025), văn bản gốc tương ứng (Thông tư 50/2024) và kho quy trình nội bộ, hệ thống cần xác định: (1) danh sách điều/khoản có thay đổi; (2) danh sách quy trình bị ảnh hưởng; (3) các khoảng trống tuân thủ và đề xuất nội dung điều chỉnh; (4) mốc hiệu lực tương ứng. Mọi kết luận đưa ra đều phải kèm trích dẫn có thể kiểm chứng được.

**Mục tiêu đo lường** (ngưỡng ban đầu, sẽ được hiệu chỉnh sau khi có kết quả nền — baseline):

- Phát hiện điều khoản thay đổi: recall ≥ 95%.
- Xác định quy trình bị ảnh hưởng: recall ≥ 85%, tỷ lệ dòng bị gắn nhãn "cần xử lý lại thủ công do thiếu căn cứ hoặc trích dẫn không xác minh được" ≤ 10% tổng số dòng trong phiếu tác động.
- Độ chính xác trích dẫn ≥ 95%.
- Thời gian phản hồi truy vấn dưới 10 giây mỗi câu hỏi; thời gian phân tích một sự kiện có quy mô tương đương Thông tư 77/2025 dưới 15 phút xử lý máy.
- Kiểm định giả thuyết agentic workflow có kiểm chứng độc lập cải thiện khả năng truy vết, độ chính xác trích dẫn và khả năng phát hiện lỗi so với RAG một lượt, thông qua thực nghiệm ablation.

**Phạm vi thực hiện:** mảng an toàn, bảo mật dịch vụ ngân hàng trực tuyến (Thông tư 50/2024, Thông tư 77/2025 và các văn bản liên quan); văn bản tiếng Việt; ứng dụng web demo gồm màn hình phê duyệt, khung trò chuyện và trung tâm thông báo trong ứng dụng.

**Ngoài phạm vi thực hiện:** tư vấn pháp lý có giá trị ràng buộc; tự động điều chỉnh hệ thống sản xuất (production); dữ liệu giao dịch hoặc dữ liệu khách hàng thật; các lĩnh vực nghiệp vụ khác ngoài phạm vi đã nêu (xem thêm Mục 12).

**Phạm vi dữ liệu thực nghiệm, cụ thể hóa:**

- Case study chính: Thông tư 50/2024/TT-NHNN và Thông tư 77/2025/TT-NHNN.
- Golden set đánh giá: 10–15 sự kiện sửa đổi thật của NHNN hoặc lĩnh vực ngân hàng/thanh toán.
- Quy trình nội bộ: 30–50 tài liệu mô phỏng.
- Câu hỏi hỏi–đáp theo ngày hiệu lực: khoảng 100–150 câu.

Đề tài không chỉ đánh giá trên một cặp văn bản. Cặp Thông tư 50/2024 và 77/2025 được dùng để minh họa sâu toàn bộ quy trình từ phát hiện thay đổi đến phiếu tác động. Tập 10–15 sự kiện sửa đổi được dùng để đo định lượng precision, recall, độ chính xác trích dẫn, độ chính xác ngày hiệu lực và hiệu quả của các cấu hình ablation.

**Phạm vi bắt buộc của đồ án (MVP):**

- Nhập hoặc thu thập bán tự động văn bản gốc và văn bản sửa đổi.
- Tách danh sách điều/khoản bị sửa đổi (Node 1).
- Hợp nhất nội dung sửa đổi vào văn bản gốc theo ngày hiệu lực (Node 2).
- Truy xuất các quy trình nội bộ mô phỏng có khả năng bị ảnh hưởng (Node 3).
- Phân tích khoảng trống tuân thủ và sinh phiếu tác động (Node 4).
- Kiểm chứng trích dẫn (Node 5).
- Giao diện web tối giản để xem và phê duyệt phiếu tác động.
- Thực nghiệm ablation: B0, B1, M1, M2.

**Phạm vi mở rộng, chỉ thực hiện nếu còn thời gian:** crawler chạy tự động hằng ngày; phân tích văn bản dự thảo; khảo sát người dùng; lĩnh vực pháp lý thứ hai. Các thành phần này không phải lõi khoa học của đề tài — lõi là pipeline phân tích tác động và đánh giá thực nghiệm (Mục 10).

## 6. Hướng tiếp cận kỹ thuật

Hệ thống kết hợp bốn kỹ thuật, mỗi kỹ thuật được bổ sung nhằm khắc phục hạn chế của kỹ thuật liền trước.

| Kỹ thuật | Mô tả | Vai trò trong hệ thống | Hạn chế nếu sử dụng độc lập |
|---|---|---|---|
| Mô hình ngôn ngữ lớn (LLM) | Mô hình có khả năng đọc hiểu và sinh văn bản tự nhiên | Diễn giải các câu dẫn chiếu kiểu "sửa khoản 5 Điều 8 như sau", đối chiếu quy trình với quy định | Có nguy cơ sinh nội dung không có căn cứ (hallucination); không có thông tin về văn bản mới ban hành |
| RAG (truy xuất kết hợp sinh văn bản) | Truy xuất đoạn văn bản liên quan trước khi đưa cho LLM xử lý | Buộc câu trả lời của LLM dựa trên văn bản thật | Chỉ thực hiện được một lượt truy xuất–trả lời, không xử lý được chuỗi tác vụ nhiều bước |
| Agent | LLM được giao một vai trò cụ thể, có quyền sử dụng công cụ (tìm kiếm, tra cứu phiên bản, đối chiếu) | Mỗi bước nghiệp vụ được đảm nhận bởi một agent chuyên trách | Một agent đảm nhận toàn bộ quy trình dẫn đến prompt phức tạp, khó kiểm thử |
| Agentic workflow (nhiều node) | Nhiều node — một số là LLM-agent, một số là mã nguồn xác định — phối hợp theo một quy trình cố định, có node đóng vai trò kiểm chứng node khác | Tách thành 5 node chuyên trách, thực hiện song song, có node kiểm chứng độc lập | Chi phí vận hành cao hơn; cần được chứng minh tính hiệu quả bằng thực nghiệm, không mặc định là luôn tốt hơn |

**Yêu cầu về khả năng giải thích (XAI).** Trong lĩnh vực pháp chế, một kết luận không có căn cứ sẽ không có giá trị sử dụng. Vì vậy, mỗi dòng trong phiếu tác động gồm ba thành phần: trích dẫn Điều/Khoản có thể truy xuất trực tiếp, lý do liên quan, và mức độ tin cậy. Những dòng mà Node 5 (Citation Verification) không xác nhận được trích dẫn sẽ bị chặn hoặc được gắn nhãn "cần người xử lý".

**Công trình liên quan và khoảng trống nghiên cứu:**

| Nhóm | Công trình/nguồn | Điểm có thể tham khảo |
|---|---|---|
| Multi-agent trong tuân thủ tài chính | AWS: Amazon Bedrock kết hợp CrewAI | Mẫu kiến trúc pipeline: tóm tắt quy định → đánh giá tác động → hướng dẫn xử lý |
| Sản phẩm thương mại | Regology — Policy Gap Analysis | Nghiệp vụ đối chiếu chính sách nội bộ với nghĩa vụ pháp lý |
| Kiểm chứng hình thức | Kết hợp LLM với bộ giải SMT | Ý tưởng kiểm chứng bằng logic hình thức (hướng mở rộng) |
| Phân tích tác động thay đổi quy định | ProReFiCIA | Bộ metric recall và tỷ lệ cần phê duyệt thủ công: recall 85,7%, tỷ lệ phê duyệt 3%; kết hợp RAG đạt recall 95,8% |
| Văn bản pháp luật tiếng Việt | VLegal-Bench, TVPL | Dữ liệu và benchmark tiếng Việt cho bài toán truy xuất pháp lý |

**Khoảng trống mà đề tài hướng đến giải quyết:** hiện chưa có hệ thống liên kết trực tiếp văn bản pháp quy của NHNN với quy trình nội bộ ngân hàng; các bộ benchmark tiếng Việt hiện có mới tập trung đo lường tác vụ hỏi–đáp, chưa đo lường tác vụ phân tích tác động thay đổi quy định; và còn thiếu số liệu thực nghiệm cho biết trong điều kiện nào agentic workflow nhiều bước thực sự mang lại lợi ích so với các phương án đơn giản hơn.

## 7. Kiến trúc hệ thống

Hệ thống được thiết kế như một agentic workflow gồm các node xử lý chuyên trách, không phải một tập hợp agent tự trị đồng nhất: một số node sử dụng LLM-agent để suy luận ngữ nghĩa, một số node sử dụng mã nguồn xác định (deterministic) để bảo đảm tính lặp lại và khả năng kiểm toán. Cách thiết kế này giúp tách riêng các loại lỗi theo từng bước — lỗi phát hiện thay đổi, lỗi hợp nhất hiệu lực, lỗi truy xuất quy trình, lỗi suy luận tác động và lỗi trích dẫn — thay vì gộp chung vào một hộp đen duy nhất. Hệ thống bao gồm một bộ theo dõi văn bản vận hành theo lịch trình cố định, năm node chuyên trách, một kho tri thức dùng chung, và một bộ điều phối được triển khai bằng LangGraph (thực thi bằng mã nguồn xác định, không sử dụng LLM).

**Phân công nhiệm vụ giữa các node trong workflow:**

| Thành phần | Nhiệm vụ cụ thể | Loại node | Hạn chế được giải quyết | Model sử dụng | Phụ thuộc đầu vào | Cơ chế thực thi |
|---|---|---|---|---|---|---|
| Bộ theo dõi (không phải node xử lý) | Kiểm tra vbpl.vn hằng ngày, tải văn bản NHNN mới ban hành | Deterministic | V1 | Không sử dụng LLM | — | Chạy theo lịch, mỗi ngày một lần |
| Node 1 — Change Extraction (Phát hiện thay đổi) | Tách văn bản sửa đổi thành danh sách thay đổi theo từng Điều/Khoản | LLM-assisted | V2 | Regex kết hợp mô hình quy mô nhỏ, chỉ dùng LLM khi quy tắc không khớp | Văn bản đầu vào | Thực thi một lần mỗi sự kiện, xuất kết quả tuần tự theo từng điều |
| Node 2 — Consolidation (Hợp nhất) | Ghép nội dung thay đổi vào văn bản gốc, gắn ngày hiệu lực | Deterministic | V2 | Mã nguồn xác định là chính | Kết quả của Node 1 (theo từng điều) | Xử lý song song theo từng điều khoản |
| Node 3 — Impact Retrieval (Xác định phạm vi tác động) | Lọc tập quy trình có khả năng liên quan (top-k) bằng kỹ thuật tìm kiếm, xác nhận lại bằng LLM | Retrieval-based | V3 | Tìm kiếm hybrid kết hợp rerank, LLM chỉ xác nhận | Kết quả của Node 2 (theo từng điều) | Xử lý song song theo từng điều khoản |
| Node 4 — Gap Analysis Agent (Phân tích khoảng trống) | Xác định đoạn nội dung không còn phù hợp, đề xuất nội dung điều chỉnh, gán bộ phận phụ trách | LLM-agent | V3, V4 | Mô hình quy mô lớn | Kết quả của Node 3 (theo từng cặp điều khoản–quy trình) | Xử lý song song theo từng cặp điều khoản × quy trình |
| Node 5 — Citation Verification (Kiểm chứng) | Đối chiếu trích dẫn với văn bản gốc, gán mức độ tin cậy | Verification node | V5 | Đối chiếu chuỗi bằng mã nguồn là chính; mô hình quy mô nhỏ chỉ dùng khi không khớp (fallback) | Kết quả của Node 4 (theo từng dòng) | Xử lý song song theo từng dòng |

Cột "Loại node" thể hiện mức độ tham gia của LLM vào từng bước: *Deterministic* (quy tắc/mã nguồn thuần, không có LLM), *LLM-assisted* (quy tắc là chính, LLM chỉ xử lý phần quy tắc không khớp), *Retrieval-based* (kỹ thuật tìm kiếm là chính, LLM chỉ xác nhận lại), *LLM-agent* (LLM giữ vai trò suy luận chính), *Verification node* (đối chiếu bằng mã nguồn là chính, LLM chỉ là phương án dự phòng). Mục đích của cách phân loại này là thể hiện tường minh rằng hệ thống không để LLM quyết định mọi bước xử lý, mà chỉ sử dụng LLM ở những bước thực sự cần suy luận ngữ nghĩa.

**Căn cứ lựa chọn kiến trúc nhiều node.** Mỗi bước xử lý đòi hỏi công cụ và ngữ cảnh khác nhau (bộ phân tích văn bản, truy vấn phiên bản, tìm kiếm quy trình, đối chiếu chuỗi). Việc tách vai trò cho phép kiểm thử và thay thế từng bước một cách độc lập; Node 5 (Citation Verification) được tách riêng khỏi Node 4 nhằm giảm nguy cơ sinh nội dung không có căn cứ. Đây là một giả thuyết thiết kế, sẽ được kiểm định bằng thực nghiệm ablation trình bày tại Mục 10.

**Yêu cầu tính xác định đối với Node 2 (Consolidation).** Việc ghép nội dung sửa đổi vào văn bản gốc và gắn ngày hiệu lực là một suy luận có quy tắc tường minh (căn cứ vào số hiệu văn bản, ngày tháng, và các từ khóa như "sửa đổi", "bãi bỏ"), do đó nên được triển khai bằng mã nguồn xác định thay vì LLM: cùng một văn bản đầu vào phải luôn cho ra cùng một kết quả hợp nhất, nhằm bảo đảm khả năng đối chiếu phục vụ kiểm toán và cung cấp cho Node 5 (Citation Verification) một bản gốc ổn định để so khớp. LLM chỉ được sử dụng khi quy tắc không áp dụng được cho một số trường hợp diễn đạt đặc biệt. Trường hợp văn bản gốc được đính chính sau khi phiếu tác động đã được gửi phê duyệt, hệ thống sẽ tính toán lại toàn bộ và mở một vòng phê duyệt mới, thay vì điều chỉnh âm thầm phiếu đã gửi trước đó — bảo đảm người phê duyệt luôn xem xét đúng nội dung mới nhất trước khi xác nhận.

**Cơ chế xử lý song song và tối ưu thời gian xử lý.** Các node chỉ phụ thuộc lẫn nhau trong phạm vi cùng một điều khoản; các điều khoản khác nhau được xử lý song song. Node 1 xuất kết quả theo từng điều khoản ngay khi tách xong, cho phép điều khoản đầu tiên đã được Node 4 xử lý trong khi Node 1 vẫn đang xử lý các điều khoản còn lại. Nhờ đó, thời gian xử lý một sự kiện gần tương đương với thời gian xử lý điều khoản chậm nhất, thay vì tổng thời gian xử lý của toàn bộ các điều khoản. Các nguyên tắc tối ưu bổ sung gồm:

- Tiền xử lý ngoại tuyến: tách Điều/Khoản, lập chỉ mục kho văn bản, tạo embedding cho quy trình, và tính trước bản hợp nhất của các văn bản đã có.
- Xử lý song song theo từng điều khoản và theo từng cặp điều khoản–quy trình (mô hình map-reduce trong LangGraph).
- Lọc sớm: Node 3 chọn ra tập quy trình khả năng liên quan cao nhất (top-k) bằng kỹ thuật tìm kiếm, giới hạn số lượng quy trình mà LLM cần xử lý.
- Phân bổ mô hình phù hợp với từng bước: chỉ Node 4 sử dụng mô hình quy mô lớn.
- Ưu tiên kiểm chứng chi phí thấp: đối chiếu chuỗi bằng mã nguồn trước, chỉ gọi LLM khi không khớp được, giới hạn tối đa hai vòng lặp.
- Lưu bộ nhớ đệm theo cặp điều khoản × quy trình: khi một quy trình thay đổi, chỉ xử lý lại các cặp liên quan đến quy trình đó.

Đối với tác vụ tra cứu, hệ thống bỏ qua Node 1, 3 và 4, cho thời gian phản hồi ở mức giây. Đối với tác vụ rà soát định kỳ, phần thời gian được tiết kiệm lớn nhất là thời gian xử lý của con người — từ việc tự đọc và đối chiếu toàn bộ văn bản sang chỉ cần xem xét và phê duyệt phiếu tác động. Thời gian thực tế sẽ được đo đạc trong thực nghiệm, bao gồm so sánh giữa xử lý tuần tự và xử lý song song về thời gian và chi phí token.

### Chuẩn hóa đầu ra giữa các node

Mỗi node xuất một bản ghi JSON có cấu trúc rõ ràng, nhằm bảo đảm các node có thể được kiểm thử độc lập và dữ liệu trung gian có thể dùng lại cho thực nghiệm ablation.

Ví dụ schema cho một thay đổi do Node 1/Node 2 sinh ra:

```json
{
  "change_id": "TT77_2025_Dieu8_Khoan5",
  "source_document": "77/2025/TT-NHNN",
  "target_document": "50/2024/TT-NHNN",
  "change_type": "modify",
  "affected_article": "Điều 8",
  "affected_clause": "Khoản 5",
  "new_text": "...",
  "effective_date": "2026-03-01",
  "applicable_subject": "all"
}
```

Ví dụ schema cho một dòng trong phiếu tác động, do Node 3–5 sinh ra:

```json
{
  "impact_id": "...",
  "change_id": "...",
  "process_id": "QT-IT-03",
  "affected_section": "Bước 4",
  "gap_description": "...",
  "recommended_action": "...",
  "responsible_department": ["Công nghệ thông tin", "Sản phẩm"],
  "deadline": "2026-03-01",
  "citations": [
    {
      "document": "50/2024/TT-NHNN as amended by 77/2025/TT-NHNN",
      "article": "Điều 8",
      "clause": "Khoản 5",
      "quote": "..."
    }
  ],
  "verification_status": "verified",
  "confidence": 0.86
}
```

Trong lĩnh vực pháp chế, một kết luận đúng về mặt ngữ nghĩa nhưng không truy xuất được căn cứ vẫn không đủ điều kiện sử dụng. Vì vậy, Node 5 (Citation Verification) không phải một thành phần phụ trợ mà là điều kiện bắt buộc của cấu hình đầy đủ M2: một bản ghi không đạt `verification_status: "verified"` không được đưa thẳng vào phiếu tác động chính thức, mà phải chuyển sang hàng cần xử lý thủ công.

## 8. Công nghệ sử dụng

Nguyên tắc lựa chọn là ưu tiên công cụ mã nguồn mở, có thể vận hành trên máy tính cá nhân hoặc GPU miễn phí, nhằm không phụ thuộc vào hạ tầng riêng của đơn vị thực tập. Cần lưu ý rằng bộ theo dõi tự động hằng ngày không thuộc lõi khoa học của đề tài — đây là thành phần thuộc phạm vi mở rộng (Mục 5); lõi khoa học là pipeline năm node phân tích tác động và đánh giá thực nghiệm đi kèm.

**Lưu ý về ranh giới xử lý dữ liệu nhạy cảm.** Trong giai đoạn thử nghiệm, do quy trình nội bộ sử dụng dữ liệu mô phỏng, việc gọi trực tiếp API của các nhà cung cấp LLM thương mại không phát sinh vấn đề. Nếu ở giai đoạn sau, hệ thống được nạp quy trình nội bộ thật — có thể xem là dữ liệu nhạy cảm — phần xử lý dữ liệu đó cần được chuyển sang mô hình tự triển khai (self-hosted) thay vì gửi nguyên văn ra dịch vụ bên ngoài. Vì vậy, kiến trúc nên tách sẵn một lớp định tuyến theo mức độ nhạy cảm của dữ liệu, thay vì gọi trực tiếp SDK của nhà cung cấp mô hình rải rác trong mã nguồn, để việc chuyển đổi sau này chỉ cần thực hiện tại một điểm duy nhất.

| Thành phần | Lựa chọn đề xuất | Căn cứ lựa chọn | Phương án thay thế |
|---|---|---|---|
| Điều phối agent | LangGraph | Hỗ trợ đồ thị trạng thái, xử lý song song theo mô hình map-reduce, checkpoint, và bước chờ phê duyệt của con người | CrewAI, AutoGen |
| LLM | API thương mại cho giai đoạn thử nghiệm; mô hình mã nguồn mở dưới 8 tỷ tham số (Qwen) cho thực nghiệm ablation | Cân bằng giữa chất lượng và chi phí | Gemma |
| Embedding | bge-m3 hoặc mô hình embedding tiếng Việt tương đương | Hỗ trợ tiếng Việt, kết hợp biểu diễn dense và sparse | multilingual-e5 |
| Tìm kiếm | Hybrid BM25 kết hợp vector, có rerank | Văn bản pháp luật đòi hỏi khớp chính xác số hiệu | Chỉ dùng vector |
| Lưu trữ | PostgreSQL kết hợp pgvector; bảng lưu phiên bản Điều/Khoản theo ngày hiệu lực | Hỗ trợ truy vấn "nội dung có hiệu lực tại ngày X" | Qdrant kết hợp SQLite |
| Bộ theo dõi văn bản | Cron kết hợp script thu thập dữ liệu | Đơn giản, đáp ứng đủ tần suất kiểm tra hằng ngày | Airflow |
| Tiền xử lý tiếng Việt | underthesea/pyvi; quy tắc regex tách theo cấu trúc Văn bản – Điều – Khoản – Điểm | Cấu trúc văn bản pháp luật có tính quy tắc cao | — |
| Thông báo | Trung tâm thông báo trong ứng dụng (bảng lưu trong PostgreSQL) | Không phụ thuộc hạ tầng gửi thư bên ngoài, đơn giản cho bản demo | Email (SMTP), Microsoft Teams, Zalo OA |
| Giao diện | Streamlit hoặc Next.js | Đáp ứng yêu cầu màn hình phê duyệt và khung trò chuyện | Gradio |
| Đánh giá | Ragas/DeepEval kết hợp script tự xây dựng | Phục vụ đánh giá theo phương pháp LLM-as-judge và các metric truy xuất | — |
| Theo dõi vận hành (tracing) | Langfuse | Ghi log từng bước xử lý của agent, phục vụ truy vết | LangSmith |

Một số lưu ý kỹ thuật đã được kiểm chứng trong quá trình xây dựng đề xuất: khi truy xuất được một đoạn văn bản, nên mở rộng phạm vi ra toàn bộ Điều chứa đoạn đó; cần lọc bỏ các câu dẫn chiếu có tính lặp lại (ví dụ "Căn cứ...") trước khi xây dựng đồ thị liên kết văn bản.

## 9. Dữ liệu

Phương án dữ liệu được đề xuất là kết hợp ba nguồn: tự thu thập văn bản NHNN để xây dựng kho tri thức, sử dụng bộ dữ liệu có sẵn để tinh chỉnh và đánh giá module truy xuất, và tự xây dựng dữ liệu mô phỏng cho quy trình nội bộ. Việc chỉ sử dụng một nguồn duy nhất sẽ không đáp ứng đầy đủ yêu cầu của đề tài.

| Nguồn | Loại dữ liệu | Mục đích sử dụng | Lý do cần thiết |
|---|---|---|---|
| vbpl.vn (Cơ sở dữ liệu văn bản NHNN), vanban.chinhphu.vn | Thu thập, dữ liệu thật | Xây dựng kho tri thức, tập hợp sự kiện sửa đổi, xây dựng tập dữ liệu chuẩn (golden set) | Các bộ dữ liệu có sẵn chỉ gồm đoạn văn bản rời rạc, không thể hiện quan hệ sửa đổi và ngày hiệu lực, không bao gồm văn bản mới ban hành như Thông tư 77/2025 |
| TVPL: 165.334 truy vấn huấn luyện, 10.000 truy vấn kiểm thử, 224.006 đoạn văn bản | Bộ dữ liệu có sẵn, dữ liệu thật | Tinh chỉnh mô hình embedding, đo lường Recall@k | Việc tự gán nhãn với quy mô tương đương là không khả thi trong phạm vi đề tài |
| Zalo Legal 2021 | Bộ dữ liệu có sẵn, dữ liệu thật | Đánh giá module truy xuất | Là benchmark phổ biến, thuận tiện cho việc so sánh |
| VLegal-Bench: 10.450 mẫu được chuyên gia kiểm chứng | Bộ dữ liệu có sẵn, dữ liệu thật | Lựa chọn mô hình LLM một cách khách quan | Có nhãn do chuyên gia gán, bao gồm các trường hợp suy luận qua văn bản sửa đổi |
| Quy trình nội bộ (30–50 tài liệu) | Dữ liệu mô phỏng, tự xây dựng | Đầu vào cho bước xác định phạm vi tác động | Quy trình nội bộ thật thuộc phạm vi bảo mật của tổ chức |
| Tập dữ liệu chuẩn | 10–15 sự kiện sửa đổi thật, tự gán nhãn | Kiểm thử toàn trình và ablation | Tránh đánh giá hệ thống chỉ trên một case study đơn lẻ |

Các sự kiện trong tập dữ liệu chuẩn được chọn theo nguyên tắc đa dạng về kiểu thay đổi nhưng vẫn nằm trong phạm vi kiểm soát của đồ án. Tập này nên bao gồm: sửa một khoản, sửa nhiều điều, bổ sung điều/khoản mới, bãi bỏ điều/khoản, thay thế phụ lục hoặc biểu mẫu, và trường hợp có nhiều mốc hiệu lực. Không yêu cầu mọi sự kiện đều có quy mô lớn như Thông tư 77/2025; các sự kiện nhỏ vẫn có giá trị để kiểm tra parser, kho phiên bản và bước kiểm chứng.

**Nguyên tắc thu thập dữ liệu:** ưu tiên nguồn chính thống; thu thập một lần và lưu trữ cục bộ; giới hạn tốc độ truy cập; lưu kèm đường dẫn nguồn và ngày thu thập để phục vụ truy vết. Phạm vi thu thập được giới hạn ở văn bản NHNN thuộc lĩnh vực dịch vụ trực tuyến, thanh toán và các văn bản được dẫn chiếu liên quan.

**Bảo đảm độ tin cậy của dữ liệu mô phỏng:** quy trình mô phỏng được soạn theo cấu trúc chuẩn (mục đích, phạm vi áp dụng, căn cứ pháp lý, các bước thực hiện, bộ phận chịu trách nhiệm); một số điểm được chủ đích thiết kế không phù hợp với Thông tư 77/2025 nhằm có sẵn đáp án kiểm chứng; đồng thời đề xuất nhờ người có chuyên môn trong ngành xem xét nhanh 5–10 tài liệu mẫu. Cần rà soát điều khoản giấy phép sử dụng của TVPL và VLegal-Bench trước khi đưa vào đề tài.

## 10. Phương pháp đánh giá

Hiệu quả của hệ thống được chứng minh qua ba lớp đánh giá: tập dữ liệu chuẩn (golden set) để đo độ chính xác, bộ metric cho từng module, và các so sánh đối chứng với quy trình thủ công, giải pháp chatbot thông thường, và các biến thể của chính hệ thống.

### 10.1 Tập dữ liệu chuẩn (golden set)

Tập dữ liệu chuẩn gồm 10–15 sự kiện sửa đổi thật. Trong đó, Thông tư 77/2025 sửa đổi Thông tư 50/2024 được dùng làm case study chính để trình bày chi tiết luồng xử lý. Các sự kiện còn lại được dùng chủ yếu cho đánh giá định lượng và thực nghiệm ablation (khoảng 7–10 sự kiện dùng kiểm thử, 3–5 sự kiện dùng phát triển). Toàn bộ tập được gán nhãn theo ba tầng:

| Tầng | Quy mô dự kiến | Nội dung nhãn | Phục vụ đánh giá |
|---|---|---|---|
| Điều khoản thay đổi | Toàn bộ thay đổi trong 10–15 sự kiện | Loại thay đổi (sửa đổi, bổ sung, bãi bỏ, thay thế), vị trí Điều/Khoản, ngày hiệu lực, đối tượng áp dụng | Node 1–2 |
| Cặp điều khoản × quy trình | Toàn bộ cặp có ảnh hưởng, kèm mẫu âm | Mức độ ảnh hưởng (cần sửa, cần xem xét, không ảnh hưởng), đoạn nội dung không phù hợp, nội dung điều chỉnh mẫu, bộ phận phụ trách | Node 3–4 |
| Câu hỏi theo ngày | Khoảng 100–150 câu | Câu hỏi, ngày đặt câu hỏi, đáp án, Điều/Khoản trích dẫn | Chế độ hỏi–đáp |

Quy trình xây dựng tập dữ liệu chuẩn gồm các bước: (1) lựa chọn sự kiện đa dạng từ danh sách văn bản sửa đổi trên vbpl.vn, bao gồm trường hợp sửa một khoản, sửa nhiều điều kèm phụ lục (như Thông tư 77/2025), bãi bỏ, và có nhiều mốc hiệu lực; (2) gán nhãn điều khoản thay đổi trực tiếp từ văn bản sửa đổi — tầng này mang tính khách quan cao; (3) xây dựng quy trình mô phỏng sau khi đã có danh sách thay đổi, với ba loại mẫu cho mỗi sự kiện: bị ảnh hưởng thật (có chủ đích cài điểm không phù hợp), mẫu tương tự nhưng không liên quan (phục vụ đo precision), và mẫu không liên quan; (4) hai người gán nhãn độc lập ở tầng cặp điều khoản–quy trình, tính hệ số Cohen's kappa, thảo luận và ghi lại lý do khi có bất đồng; (5) khóa tập kiểm thử — chỉ điều chỉnh prompt trên tập phát triển, chạy tập kiểm thử một lần cho mỗi cấu hình cuối cùng; (6) lưu trữ các phiên bản dữ liệu ở định dạng JSONL trên hệ thống quản lý phiên bản, kèm nhật ký thay đổi.

Để tập dữ liệu chuẩn không tạo lợi thế không thực tế cho hệ thống, quy trình mô phỏng được viết trước khi chạy thử hệ thống, sử dụng cách diễn đạt khác với từ ngữ trong văn bản luật, và một phần được soạn bởi người khác.

Cách tách case study chính và tập đánh giá giúp đề tài vừa có một ví dụ đủ sâu để trình bày nghiệp vụ, vừa có đủ số lượng sự kiện để tránh kết luận dựa trên một ví dụ đơn lẻ.

### 10.2 Bộ metric đánh giá

| Tầng đánh giá | Metric | Phương pháp đo | Mục tiêu ban đầu |
|---|---|---|---|
| Phát hiện thay đổi | Precision, recall theo Điều/Khoản | Đối chiếu với tập dữ liệu chuẩn | Recall ≥ 95% |
| Truy xuất | Recall@k, MRR | Tập kiểm thử TVPL, Zalo Legal | Không thấp hơn baseline đã công bố |
| Xác định phạm vi tác động | Recall quy trình bị ảnh hưởng; tỷ lệ dòng cần xử lý lại thủ công do thiếu căn cứ hoặc trích dẫn không xác minh được | Tập dữ liệu chuẩn | Recall ≥ 85%, tỷ lệ dòng cần xử lý lại thủ công do thiếu căn cứ hoặc trích dẫn không xác minh được ≤ 10% |
| Trích dẫn | Citation accuracy, faithfulness | Đối chiếu chuỗi kết hợp LLM-as-judge | ≥ 95% |
| Mốc hiệu lực | Độ chính xác về ngày | Tập dữ liệu chuẩn | 100% |
| Hỏi–đáp | Tỷ lệ trả lời đúng theo văn bản có hiệu lực, độ trễ | 100–150 câu hỏi theo ngày | Dưới 10 giây mỗi câu |
| Vận hành | Thời gian xử lý, chi phí token mỗi sự kiện; so sánh tuần tự và song song | Nhật ký Langfuse | Dưới 15 phút mỗi sự kiện |
| Người dùng | Đánh giá của 3–5 người dùng (thang điểm 1–5) | Phiếu khảo sát | ≥ 4/5 |

Để hạn chế hiện tượng LLM-as-judge đánh giá thiên lệch, đề tài sẽ chấm tay ngẫu nhiên 20% mẫu và báo cáo mức độ đồng thuận giữa đánh giá của con người và của mô hình. Bên cạnh đó, để tránh thiên lệch mang tính hệ thống — ví dụ trường hợp cùng một mô hình vừa sinh câu trả lời vừa tự chấm điểm cao cho chính kết quả của mình — mô hình đóng vai trò giám khảo cần khác cả về kiến trúc lẫn nhà cung cấp so với mô hình được Node 4 (Gap Analysis Agent) sử dụng, không chỉ đơn thuần là một phiên bản khác của cùng một nhà cung cấp.

### 10.3 So sánh đối chứng

| Loại so sánh | Phương pháp thực hiện | Mục tiêu chứng minh |
|---|---|---|
| Hệ thống so với quy trình thủ công | 4–6 người tham gia thực hiện 2–3 sự kiện; mỗi người xử lý một sự kiện theo cách thủ công và một sự kiện có hỗ trợ của hệ thống (thiết kế đổi chéo); đo thời gian, recall, và lỗi trích dẫn | Chứng minh hệ thống tiết kiệm thời gian mà không bỏ sót công việc |
| Hệ thống so với chatbot thông thường | Cung cấp văn bản gốc, văn bản sửa đổi và quy trình mô phỏng vào một LLM chat thông thường, với cùng yêu cầu xử lý | Chứng minh giá trị của kiến trúc chuyên biệt so với việc chỉ sử dụng một LLM có năng lực cao |
| Thực nghiệm ablation | So sánh bốn cấu hình trên cùng tập dữ liệu chuẩn và cùng LLM: B0 (RAG một lượt), B1 (một agent có công cụ hỗ trợ), M1 (agentic workflow đầy đủ nhưng không có bước kiểm chứng), M2 (cấu hình đầy đủ) | Xác định mức độ đóng góp của từng thành phần kiến trúc |
| Hỏi–đáp theo ngày | So sánh với RAG không sử dụng kho lưu trữ theo phiên bản | Chứng minh khả năng khắc phục lỗi trả lời theo văn bản đã hết hiệu lực |

Các cấu hình B0, B1, M1 và M2 được chạy trên cùng tập 10–15 sự kiện sửa đổi để bảo đảm so sánh công bằng. Case study Thông tư 77/2025 được dùng để phân tích định tính sâu hơn về khả năng truy vết, trải nghiệm phê duyệt và các lỗi thực tế mà từng cấu hình mắc phải.

**Tiêu chí kết luận hệ thống đạt hiệu quả:** recall không thấp hơn kết quả xử lý thủ công; thời gian xử lý của con người giảm rõ rệt; cấu hình M2 vượt trội so với B0 và so với chatbot thông thường về độ chính xác trích dẫn. Trong trường hợp M2 không vượt trội so với B0, kết quả này vẫn được xem là một kết luận khoa học có giá trị. Do quy mô mẫu nhỏ, phần so sánh với người thực hiện thủ công được báo cáo dưới hình thức nghiên cứu tình huống (case study), không đưa ra kết luận về ý nghĩa thống kê.

### 10.4 Phân tích lỗi lan truyền giữa các node

Vì các node phụ thuộc tuần tự theo chuỗi Node 1 → Node 3 → Node 4 → Node 5 trong phạm vi một điều khoản, lỗi ở một node đầu chuỗi có thể làm mất toàn bộ phần việc của các node phía sau. Đề tài bổ sung phân tích cụ thể: lỗi ở Node 1 ảnh hưởng thế nào đến Node 3–4; nếu Node 3 truy xuất thiếu quy trình thì Node 4 không còn đầu vào để phát hiện tác động; và Node 5 chặn được bao nhiêu phần trăm lỗi hallucination hoặc trích dẫn sai trước khi tới tay người phê duyệt.

| Loại lỗi | Node phát sinh | Cách phát hiện | Ảnh hưởng |
|---|---|---|---|
| Bỏ sót điều khoản sửa đổi | Node 1 | So với golden set | Làm mất toàn bộ tác động liên quan đến điều khoản đó |
| Truy xuất thiếu quy trình liên quan | Node 3 | Recall@k | Node 4 không có đầu vào để phân tích, tác động thật bị bỏ sót |
| Đề xuất không có căn cứ | Node 4 | Node 5 kiểm chứng | Bị chặn hoặc chuyển sang hàng cần xử lý thủ công |
| Sai ngày hiệu lực | Node 2 | So với nhãn ngày hiệu lực trong golden set | Gây sai thời hạn triển khai cho các bộ phận nghiệp vụ |

## 11. Kế hoạch thực hiện

Kế hoạch dự kiến thực hiện trong 16 tuần; mốc thời gian cụ thể cần được điều chỉnh cho phù hợp với hạn nộp đồ án của Nhà trường.

| Tuần | Nội dung |
|---|---|
| 1–2 | Thu thập tài liệu, chuẩn hóa văn bản, thiết kế schema dữ liệu (change record, impact record) |
| 3–4 | Xây dựng Node 1 parser điều/khoản, Node 2 consolidation và kho lưu phiên bản văn bản |
| 5–6 | Xây dựng Node 3 (hybrid retrieval cho quy trình nội bộ) |
| 7–8 | Xây dựng Node 4 (gap analysis) và thiết kế prompt/schema đầu ra |
| 9 | Xây dựng Node 5 (citation verification) |
| 10 | Tích hợp toàn bộ workflow trên LangGraph |
| 11 | Xây dựng giao diện phê duyệt tối giản |
| 12–13 | Xây dựng golden set và dữ liệu quy trình mô phỏng |
| 14 | Chạy thực nghiệm ablation (B0, B1, M1, M2) |
| 15 | Phân tích kết quả thực nghiệm |
| 16 | Hoàn thiện báo cáo và demo |

Trong trường hợp thời gian không đủ, đề tài ưu tiên lược bỏ theo thứ tự: crawler chạy tự động hằng ngày, khảo sát người dùng, và lĩnh vực pháp lý thứ hai — đồng thời giữ nguyên phần thực nghiệm ablation và so sánh với quy trình thủ công, vì đây là phần đóng góp khoa học cốt lõi của đề tài.

## 12. Hướng mở rộng

Kiến trúc năm node trong agentic workflow không gắn chặt với lĩnh vực ngân hàng: khi áp dụng cho lĩnh vực khác, chỉ cần thay thế kho văn bản pháp quy và bộ quy trình mô phỏng tương ứng. Đồ án chính tập trung vào một lĩnh vực duy nhất; nếu điều kiện thời gian cho phép, đề tài có thể bổ sung một lĩnh vực thứ hai nhằm kiểm chứng khả năng khái quát hóa của kiến trúc.

| Lĩnh vực | Cơ quan quản lý | Văn bản/khung pháp lý nổi bật | Mức độ tương đồng với phạm vi hiện tại | Ghi chú |
|---|---|---|---|---|
| Fintech, trung gian thanh toán, ví điện tử | NHNN | Nghị định 94/2025 về cơ chế thử nghiệm (sandbox) Fintech | Rất gần | Thông tư 50/2024 cũng điều chỉnh dịch vụ thanh toán trực tuyến; cần rà soát phạm vi áp dụng cụ thể |
| Phòng, chống rửa tiền (AML) | NHNN và các bộ, ngành liên quan | Luật Phòng, chống rửa tiền và văn bản hướng dẫn | Gần | Áp dụng cho cả lĩnh vực ngân hàng, chứng khoán và bảo hiểm — phù hợp để thử nghiệm phân tích tác động liên ngành |
| Chứng khoán | Bộ Tài chính, Ủy ban Chứng khoán Nhà nước | Luật Chứng khoán và thông tư hướng dẫn | Trung bình | Cơ chế thử nghiệm cho lĩnh vực chứng khoán dự kiến áp dụng từ năm 2028 |
| Bảo hiểm | Bộ Tài chính | Luật Kinh doanh bảo hiểm và văn bản hướng dẫn | Trung bình | Quy trình thẩm định và bồi thường tương đối thuận lợi để mô phỏng |
| Tài sản mã hóa | Bộ Tài chính | Nghị quyết 05/2025/NQ-CP, thí điểm 5 năm kể từ ngày 09/9/2025 | Xa | Khung pháp lý còn mới, dự kiến sẽ có nhiều văn bản bổ sung; còn một số điểm chưa rõ ràng, ví dụ cơ quan thẩm định giá trị tài sản |

**Hướng nghiên cứu tiếp theo — phân tích tác động liên ngành:** đối với một tập đoàn tài chính có cả ngân hàng và công ty chứng khoán trực thuộc, khi quy định về phòng, chống rửa tiền thay đổi, quy trình của cả hai đơn vị đều bị ảnh hưởng. Hướng mở rộng này đề xuất mỗi agent chuyên trách một lĩnh vực pháp lý riêng, kết hợp thêm một agent tổng hợp có nhiệm vụ phát hiện xung đột giữa các bộ quy định.

Đề tài đề xuất lựa chọn Fintech/thanh toán (có mức độ tương đồng cao nhất, có thể tái sử dụng dữ liệu đã thu thập) hoặc phòng, chống rửa tiền (thể hiện rõ lợi thế phân tích liên ngành) làm lĩnh vực thứ hai, nếu điều kiện thời gian cho phép.

Phiên bản đồ án ưu tiên các văn bản có cấu trúc Điều/Khoản và quan hệ sửa đổi rõ ràng. Việc mở rộng sang công văn hướng dẫn, FAQ, bài viết nghiệp vụ hoặc tài liệu pháp lý đa nguồn đòi hỏi thêm tầng chuẩn hóa tài liệu, phân loại giá trị pháp lý và xử lý xung đột hiệu lực, nên được xem là hướng phát triển sau đồ án.

## 13. Rủi ro và hạn chế

Hai rủi ro đáng chú ý nhất của đề tài là dữ liệu mô phỏng không phản ánh đầy đủ thực tế vận hành, và khả năng agentic workflow không vượt trội so với RAG một lượt; cả hai đều có phương án xử lý đi kèm.

| Rủi ro | Mức độ | Biện pháp giảm thiểu |
|---|---|---|
| Dữ liệu mô phỏng thiếu tính thực tế, làm giảm sức thuyết phục của kết quả | Cao | Xây dựng theo cấu trúc chuẩn, nhờ người có chuyên môn trong ngành xem xét; trình bày rõ hạn chế này trong báo cáo |
| Agentic workflow không vượt trội so với RAG một lượt | Trung bình | Thực nghiệm ablation là đóng góp khoa học chính của đề tài; một kết quả phủ định giả thuyết vẫn được xem là kết quả có giá trị |
| LLM sinh nội dung không có căn cứ (hallucination) đối với điều khoản pháp lý | Cao | Node 5 (Citation Verification) đối chiếu chuỗi với văn bản gốc; từ chối đưa ra kết luận khi không xác nhận được trích dẫn |
| Văn bản thu thập bị lỗi định dạng, dẫn đến tách sai Điều/Khoản | Trung bình | Chuẩn hóa dữ liệu đầu vào và kiểm tra tỷ lệ lỗi tách trước khi lập chỉ mục |
| Chi phí sử dụng API vượt ngân sách dự kiến | Thấp | Sử dụng cơ chế cache, áp dụng mô hình quy mô nhỏ cho các bước xử lý đơn giản |
| Phạm vi đề tài mở rộng ngoài kiểm soát | Trung bình | Giới hạn thực hiện trong một lĩnh vực nghiệp vụ cho đến khi hoàn tất thực nghiệm ablation |

Một số nguyên tắc quản trị được áp dụng xuyên suốt đề xuất nhằm bảo đảm tính an toàn và khả năng kiểm soát của hệ thống. Các nguyên tắc này cũng là lý do hệ thống được mô tả nhất quán ở mức "tạo phiếu tác động sơ bộ để người có thẩm quyền xem xét", không phải "tự động kết luận tuân thủ":

- Người phê duyệt không được đồng thời là người đã đóng góp nội dung cho chính đề xuất đó (Mục 4).
- Khi nội dung đã thay đổi sau khi một vòng phê duyệt được mở, vòng phê duyệt cũ mất hiệu lực và phải tiến hành phê duyệt lại trên nội dung mới nhất (Mục 7).
- Kết quả không chắc chắn — trường hợp mô hình thiếu tự tin hoặc trích dẫn không khớp — được giữ lại để chờ xử lý thủ công, hệ thống không tự suy đoán hay tự động thử lại nhiều lần một cách không kiểm soát (đã áp dụng tại Node 5, Mục 7).
- Mô hình đóng vai trò giám khảo trong đánh giá cần khác cả kiến trúc lẫn nhà cung cấp so với mô hình sinh câu trả lời, không chỉ đơn thuần là một phiên bản khác (Mục 10).
- Trí tuệ nhân tạo chỉ đóng vai trò đề xuất; quyết định cho phép triển khai tiếp hay không thuộc về người phê duyệt, không thuộc về mô hình — nhất quán với nguyên tắc "hệ thống không tự sửa quy trình hoặc hệ thống công nghệ thông tin" đã nêu tại Mục 3.

## Tài liệu tham khảo

- AWS — Multi-agent tuân thủ tài chính với Amazon Bedrock và CrewAI.
- Regology — Policy Gap Analysis.
- Neuro-Symbolic Compliance (arXiv 2601.06181).
- ProReFiCIA (arXiv 2511.00262).
- VLegal-Bench (arXiv 2512.14554).
- TVPL dataset (arXiv 2412.00657).
- Thông tư 77/2025/TT-NHNN — vanban.chinhphu.vn.
- Thông tư 77/2025/TT-NHNN — thuvienphapluat.vn.
- Tăng cường an toàn, bảo mật dịch vụ trực tuyến trong ngành ngân hàng — div.gov.vn.
- VNBA — Dự thảo Thông tư về ứng dụng trí tuệ nhân tạo trong ngành ngân hàng.
- Công Thương — Đòi hỏi mới từ việc ứng dụng trí tuệ nhân tạo trong ngân hàng.
- Cơ sở dữ liệu văn bản quy phạm pháp luật Ngân hàng Nhà nước — vbpl.vn.
