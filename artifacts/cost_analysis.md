# Phân tích ngắn gọn về chi phí khi xây dựng đồ thị

## 1. Quy mô dữ liệu đầu vào

Trên bộ dữ liệu `Tech Company Corpus` hiện tại:

- Số câu: `34`
- Số từ: `236`
- Số ký tự: `1.435`
- Số triple trích xuất được: `54`
- Số node trong đồ thị: `52`
- Số cạnh trong đồ thị: `54`

## 2. Chi phí thời gian

Với phiên bản hiện tại của hệ thống, bước xây dựng đồ thị được thực hiện theo luật (`rule-based extraction`) thay vì gọi LLM ở mỗi câu. Khi đo trực tiếp trên máy với corpus hiện tại:

- Thời gian indexing: khoảng `0,0021 giây`

Nhận xét:

- Chi phí thời gian này rất thấp vì toàn bộ quá trình chỉ gồm tách câu, áp dụng biểu thức chính quy và thêm cạnh vào `NetworkX`.
- Với tập dữ liệu nhỏ, thời gian xây dựng đồ thị gần như không đáng kể.
- Nếu mở rộng sang hàng nghìn câu, thời gian vẫn chủ yếu tăng theo số lượng câu và số triple sinh ra.

## 3. Chi phí token usage

### Trường hợp hiện tại: không dùng LLM để trích xuất

- Token usage gần như bằng `0` ở bước xây dựng đồ thị
- Lý do: hệ thống hiện đang dùng luật để nhận diện thực thể và quan hệ, nên không phát sinh chi phí API trong pha indexing

### Trường hợp mở rộng: dùng LLM để trích xuất triple

Nếu mỗi câu được gửi vào LLM để trích xuất thực thể và quan hệ, có thể ước lượng sơ bộ như sau:

- Tổng kích thước corpus: `1.435` ký tự
- Quy đổi gần đúng: khoảng `350 - 450 token đầu vào`
- Nếu cộng thêm system prompt và format JSON đầu ra, tổng chi phí cho toàn bộ pha indexing có thể vào khoảng `1.200 - 2.000 token`

Nhận xét:

- Phần tốn token nhất không phải dữ liệu gốc, mà là prompt hướng dẫn và phần output có cấu trúc.
- Nếu gọi LLM riêng cho từng câu, tổng token sẽ tăng mạnh do phải lặp lại prompt nhiều lần.
- Vì vậy, với bài toán nhỏ hoặc dữ liệu có cấu trúc rõ, cách làm `rule-based` hoặc xử lý theo batch sẽ tiết kiệm hơn đáng kể.

## 4. Kết luận ngắn gọn

Đối với bài lab này, chi phí xây dựng đồ thị là thấp cả về thời gian lẫn token:

- Về thời gian: chỉ khoảng `0,0021 giây` với corpus hiện tại
- Về token: gần như `0` nếu dùng luật; nếu dùng LLM thì chi phí chỉ ở mức thấp đến trung bình do tập dữ liệu còn nhỏ

Nói ngắn gọn, phần indexing trong phiên bản hiện tại là rẻ, nhanh và phù hợp để minh họa quy trình GraphRAG trong môi trường học tập.
