# Bài tập 01 — Client-Server Form-Validation Split Layout (Latency Hiding)

## (A) Thông tin chung

| Hạng mục | Thông tin chi tiết |
| :--- | :--- |
| **Trường / Khoa** | Khoa Công nghệ Thông tin 2, Học viện Công nghệ Bưu chính Viễn thông - Phân viện Thành phố Hồ Chí Minh |
| **Môn học phần** | INT1405 Hệ thống Phân tán |
| **Mã sinh viên** | `N23DCCN163` |
| **Họ và tên** | Võ Gia Huy |
| **Email trường cung cấp** | `n23dccn163@student.ptithcm.edu.vn` *(tài khoản GitHub tạo repo: `vgh203`)* |
| **Nhóm bài tập** | Group 1 — Attendance Labs (Bài tập cuối Lecture 01) |

---

## (B) Mô tả bài tập, Hướng dẫn cài đặt & Minh chứng thực thi

### 1. Thông tin mô tả bài tập (Chương 01 — Lecture 01: Overview of Distributed Systems)

- **Tên bài tập:** Client-Server Form-Validation Split Layout.
- **Mục tiêu & Yêu cầu kỹ thuật như đã giao:**
  1. Thiết kế kiến trúc tách lớp Client–Server đẩy phần kiểm tra hợp lệ dữ liệu biểu mẫu lên trình duyệt phía client (JavaScript) nhằm che giấu độ trễ mạng WAN (**Latency Hiding**).
  2. Xây dựng máy chủ backend (Flask `/register`) mô phỏng độ trễ mạng WAN (~1000 ms) đồng thời vẫn duy trì lớp kiểm tra hợp lệ có thẩm quyền (*authoritative validation*) phía server.
  3. Đo đạc và đối chiếu độ trễ giữa chế độ kiểm tra phía server so với tách kiểm tra phía client, liên hệ với **Ngụy biện số 2 của Peter Deutsch** (*"Latency is zero"*).
- **Sản phẩm bàn giao (Key Deliverables):**
  - Mã nguồn ứng dụng web Flask + JS ([`app.py`](./app.py), [`templates/index.html`](./templates/index.html)) và kịch bản đo độ trễ tự động ([`main.py`](./main.py)).
  - Sơ đồ kiến trúc tách lớp và phân tích Latency Hiding ([`REPORT.md`](./REPORT.md)).
- **Thang điểm đánh giá (Grading Rubric):**
  - Architecture & Latency-Hiding Rationale: **40%**
  - Client-Server Split & Interface Design: **35%**
  - Documentation & Execution Proof: **25%**

---

### 2. Cấu trúc thư mục dự án

```text
.
├── app.py                               # Flask backend mô phỏng độ trễ WAN 1000ms và kiểm tra dữ liệu
├── templates/
│   └── index.html                       # Biểu mẫu đăng ký có công tắc bật/tắt Local JS Validation & đo RTT
├── main.py                              # Kịch bản đo đạc tự động độ trễ Server-side vs Client-side Split
├── REPORT.md                            # Sơ đồ kiến trúc tách lớp và phân tích Latency Hiding
├── requirements.txt                     # Danh sách thư viện Python cần thiết
├── screenshots/
│   └── lab1_latency_benchmark.png       # Ảnh chụp màn hình thực thi benchmark độ trễ
└── README.md                            # Tài liệu hướng dẫn và thông tin nộp bài
```

---

### 3. Hướng dẫn cài đặt và chạy chương trình

#### Yêu cầu môi trường
- **Python 3.8+**
- Thư viện: `Flask`, `requests` (khai báo trong [`requirements.txt`](./requirements.txt)).

#### Các bước cài đặt & thực thi
1. Clone repository và cài đặt thư viện:
   ```bash
   git clone https://github.com/vgh203/INT1405-Lab01-Latency-Hiding.git
   cd INT1405-Lab01-Latency-Hiding
   pip install -r requirements.txt
   ```
2. **Cách 1 — Chạy kiểm thử đo độ trễ tự động trên Console:**
   ```bash
   python main.py
   ```
   Chương trình khởi chạy Flask server cục bộ và đo thực tế 3 trường hợp: gửi dữ liệu lỗi trực tiếp lên server (~1000 ms), kiểm tra cục bộ phía client (< 1 ms), và gửi dữ liệu hợp lệ qua server xác thực.
3. **Cách 2 — Chạy giao diện Web tương tác trên trình duyệt:**
   ```bash
   python app.py
   ```
   Mở trình duyệt tại `http://127.0.0.1:5000`, thử tắt/bật nút **Local Validation** để quan sát trực tiếp thời gian phản hồi (`performance.now()`).

---

### 4. Ảnh chụp màn hình minh chứng chương trình đã chạy

![Lab 01 Latency Hiding Benchmark](./screenshots/lab1_latency_benchmark.png)

> Xem thêm sơ đồ kiến trúc và phân tích chi tiết tại [`REPORT.md`](./REPORT.md).
