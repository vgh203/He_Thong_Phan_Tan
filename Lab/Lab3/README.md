# Bài tập 03 — Logical Clock Simulator (Lamport & Vector Clocks)

## (A) Thông tin chung

| Hạng mục | Thông tin chi tiết |
| :--- | :--- |
| **Trường / Khoa** | Khoa Công nghệ Thông tin 2, Học viện Công nghệ Bưu chính Viễn thông - Phân viện Thành phố Hồ Chí Minh |
| **Môn học phần** | INT1405 Hệ thống Phân tán |
| **Mã sinh viên** | `N23DCCN163` |
| **Họ và tên** | Võ Gia Huy |
| **Email trường cung cấp** | `n23dccn163@student.ptithcm.edu.vn` *(tài khoản GitHub tạo repo: `vgh203`)* |
| **Nhóm bài tập** | Group 1 — Attendance Labs (Bài tập cuối Lecture 03) |

---

## (B) Mô tả bài tập, Hướng dẫn cài đặt & Minh chứng thực thi

### 1. Thông tin mô tả bài tập (Chương 03 — Lecture 03: Time and Synchronization, Slide 53–54)

- **Tên bài tập:** Logical Clock Simulator.
- **Mục tiêu & Yêu cầu kỹ thuật như đã giao:**
  1. Khởi chạy **3 tiến trình luồng song song** (`P0`, `P1`, `P2`) giao tiếp bất đồng bộ qua các hàng đợi an toàn luồng (`queue.Queue`).
  2. Cài đặt cơ chế cập nhật **Lamport Clock** cho sự kiện nội bộ, gửi tin (`L += 1`) và nhận tin (`L = max(L_local, L_msg) + 1`).
  3. Cài đặt cơ chế hợp nhất **Vector Clock** (mảng 3 số nguyên, lấy max theo từng thành phần rồi tăng vị trí của chính tiến trình).
  4. Tự động phát hiện và ghi nhận **xung đột đồng thời (Concurrency Conflict Detection)** khi hai vector không so sánh được theo quan hệ nhân quả ($V_a \parallel V_b$).
- **Sản phẩm bàn giao (Key Deliverables):**
  - Mã nguồn thực thi Python ([`clock_simulator.py`](./clock_simulator.py), [`main.py`](./main.py)).
  - Nhật ký sự kiện thể hiện rõ từng bước cập nhật Lamport/Vector Clock và các điểm `CONFLICT DETECTED`.
  - Báo cáo kỹ thuật ([`REPORT.md`](./REPORT.md)).
- **Thang điểm đánh giá (Grading Rubric):**
  - Lamport Clock Update Mechanics: **25%**
  - Vector Clock Merge Logic: **35%**
  - Concurrency Conflict Detection: **20%**
  - Execution Log & Documentation: **20%**

---

### 2. Cấu trúc thư mục dự án

```text
.
├── clock_simulator.py                   # Cài đặt 3 luồng P0, P1, P2 với Lamport Clock, Vector Clock & Conflict Detection
├── main.py                              # Điểm khởi chạy mô phỏng chính
├── REPORT.md                            # Báo cáo thuật toán và so sánh Lamport vs Vector Clocks
├── requirements.txt                     # Khai báo phụ thuộc (chỉ dùng Python Standard Library)
├── screenshots/
│   ├── lab3_clocks_part1.png            # Ảnh chụp màn hình thực thi sự kiện (Phần 1)
│   └── lab3_clocks_trace.png            # Ảnh chụp màn hình trạng thái đồng hồ cuối & tổng số xung đột (Phần 2)
└── README.md                            # Tài liệu hướng dẫn và thông tin nộp bài
```

---

### 3. Hướng dẫn cài đặt và chạy chương trình

#### Yêu cầu môi trường
- **Python 3.8+** (chỉ sử dụng thư viện chuẩn: `threading`, `queue`, `time`, `random`).

#### Các bước cài đặt & thực thi
1. Clone repository về máy:
   ```bash
   git clone https://github.com/vgh203/INT1405-Lab03-Logical-Clocks.git
   cd INT1405-Lab03-Logical-Clocks
   ```
2. Chạy chương trình mô phỏng:
   ```bash
   python main.py
   ```
   *(Hoặc chạy trực tiếp `python clock_simulator.py`.)*

---

### 4. Ảnh chụp màn hình minh chứng chương trình đã chạy

#### 4.1. Luồng sự kiện nội bộ, gửi/nhận tin nhắn và phát hiện xung đột đồng thời (Phần 1)
![Lab 03 Logical Clocks Part 1](./screenshots/lab3_clocks_part1.png)

#### 4.2. Trạng thái đồng hồ cuối cùng của P0, P1, P2 và tổng kết (Phần 2)
![Lab 03 Logical Clocks Trace](./screenshots/lab3_clocks_trace.png)

> Xem thêm phân tích chi tiết tại [`REPORT.md`](./REPORT.md).
