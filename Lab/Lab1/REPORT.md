# BÁO CÁO KIẾN TRÚC — LAB 01: CLIENT-SERVER FORM-VALIDATION SPLIT LAYOUT

- **Trường:** Khoa Công nghệ Thông tin 2, Học viện Công nghệ Bưu chính Viễn thông - Phân viện Thành phố Hồ Chí Minh
- **Môn học phần:** INT1405 Hệ thống Phân tán
- **Sinh viên thực hiện:** Võ Gia Huy — **MSSV:** `N23DCCN163` — **Email:** `n23dccn163@student.ptithcm.edu.vn`
- **Chương / Bài giảng:** Lecture 01 — Overview of Distributed Systems (Latency Hiding)

---

## 1. Bối cảnh & Ngụy biện mạng số 2 của Peter Deutsch

Trong các hệ thống phân tán truyền thống, ứng dụng thường gửi toàn bộ biểu mẫu lên máy chủ rồi mới kiểm tra hợp lệ dữ liệu đầu vào. Trên mạng diện rộng (WAN), mỗi lượt gửi–nhận (RTT) có thể mất hàng trăm mili-giây đến hơn 1 giây. Việc coi độ trễ mạng bằng 0 chính là **Fallacy #2: "Latency is zero"** trong 8 ngụy biện kinh điển của Peter Deutsch.

## 2. Thiết kế kiến trúc tách lớp Client–Server (Latency Hiding)

Để che giấu độ trễ mạng (Latency Hiding), bài thực hành tách nhiệm vụ kiểm tra dữ liệu thành hai tầng rõ ràng:

```mermaid
sequenceDiagram
    participant U as User Browser (JS)
    participant S as Flask Backend (WAN RTT ~1000ms)

    Note over U: Mode 1: Server-side Only (No Split)
    U->>S: POST /register (invalid fields)
    Note right of S: Simulate WAN delay 1.0s
    S-->>U: 200 OK {success: false, errors: [...]} (~1000 ms)

    Note over U: Mode 2: Client-Server Split (Latency Hiding)
    U->>U: Local JS checks length, email format (< 1 ms)
    Note over U: Reject invalid input immediately (0 WAN RTT)
    U->>S: POST /register (only valid payload)
    S->>S: Authoritative server-side re-validation
    S-->>U: 200 OK {success: true}
```

### Phân định ranh giới trách nhiệm (Interface Split)
- **Tầng Client (`templates/index.html` — JavaScript):** Kiểm tra nhanh các luật cú pháp (`username >= 5`, định dạng email có `@` và `.`, `password >= 8`). Nếu sai, báo lỗi ngay dưới 1 ms và không tạo lưu lượng mạng dư thừa.
- **Tầng Server (`app.py` — Flask `/register`):** Vẫn giữ kiểm tra hợp lệ có thẩm quyền (*authoritative validation*) để chống bypass từ client giả mạo (cURL/Postman).

## 3. Kết quả đo đạc thực nghiệm (`main.py`)

| Kịch bản kiểm thử | Số lượt WAN RTT | Thời gian phản hồi đo được |
| :--- | :---: | :---: |
| Dữ liệu sai — Chỉ kiểm tra phía Server | 1 RTT | ~1000–1010 ms |
| Dữ liệu sai — Tách kiểm tra phía Client | 0 RTT | < 1 ms |
| Dữ liệu hợp lệ — Gửi lên Server xác thực | 1 RTT | ~1000–1010 ms |

Nhận xét: Tách validation lên client loại bỏ hoàn toàn các vòng RTT vô ích khi người dùng nhập sai định dạng, giảm tải băng thông và CPU cho máy chủ trong khi tầng server vẫn bảo đảm an toàn dữ liệu.
