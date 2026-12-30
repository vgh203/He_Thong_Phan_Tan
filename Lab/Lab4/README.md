# Bài tập 04 — Distributed Leader Election Simulator (Bully Algorithm)

## (A) Thông tin chung

| Hạng mục | Thông tin chi tiết |
| :--- | :--- |
| **Trường / Khoa** | Khoa Công nghệ Thông tin 2, Học viện Công nghệ Bưu chính Viễn thông - Phân viện Thành phố Hồ Chí Minh |
| **Môn học phần** | INT1405 Hệ thống Phân tán |
| **Mã sinh viên** | `N23DCCN163` |
| **Họ và tên** | Võ Gia Huy |
| **Email trường cung cấp** | `n23dccn163@student.ptithcm.edu.vn` *(tài khoản GitHub tạo repo: `vgh203`)* |
| **Nhóm bài tập** | Group 2 — Midterm Exam Labs (Bài tập cuối Lecture 04) |

---

## (B) Mô tả bài tập, Hướng dẫn cài đặt & Minh chứng thực thi

### 1. Thông tin mô tả bài tập (Chương 04 — Lecture 04: Processes and Coordination, Slide 36–37)

- **Tên bài tập:** Practical Programming Lab — Distributed Leader Election Simulator.
- **Mục tiêu & Yêu cầu kỹ thuật như đã giao:**
  1. **Kiến trúc đa luồng qua Socket (Multi-Threaded Architecture):** Khởi tạo **5 tiến trình độc lập** $P_1, P_2, P_3, P_4, P_5$ giao tiếp với nhau qua TCP Sockets (cổng `5001` đến `5005`).
  2. **Cài đặt thuật toán bầu chọn (Protocol Implementation):** Triển khai thuật toán **Bully Algorithm** (với máy trạng thái bản tin `ELECTION`, `OK`, `COORDINATOR`) kèm cơ chế phát hiện lỗi tự động qua **Heartbeat** (`HEARTBEAT` / `HEARTBEAT_ACK`).
  3. **Bơm lỗi (Fault Injection):** Giả lập sự cố Coordinator bị sập bằng cách chấm dứt luồng/socket của Leader hiện hành $P_5$ (`[SYSTEM] Active Leader P5 terminated.`).
  4. **Kiểm chứng (Verification):** Xác nhận các nút còn sống ($P_1..P_4$) phát hiện timeout, tiến hành bầu cử và tự động hội tụ bầu $P_4$ làm Leader mới.
- **Sản phẩm bàn giao (Key Deliverables):**
  - Mã nguồn thực thi hoàn chỉnh bằng Python ([`main.py`](./main.py), [`node.py`](./node.py), [`transport.py`](./transport.py)).
  - Nhật ký thực thi bầu cử (Console Election Trace Log).
  - Báo cáo thiết kế kiến trúc 2 trang ([`REPORT.md`](./REPORT.md)).
- **Thang điểm đánh giá (Grading Rubric — 10 điểm):**
  - Election Protocol Logic: **40%**
  - Automated Failure Detection: **30%**
  - Execution Trace Output: **20%**
  - Architectural Design Report: **10%**

---

### 2. Cấu trúc thư mục dự án

```text
.
├── transport.py                         # Lớp tiện ích gửi/nhận JSON qua TCP Socket
├── node.py                              # Lớp BullyNode: máy trạng thái, TCP server, Heartbeat & Bully Election
├── main.py                              # Kịch bản mô phỏng tự động toàn bộ vòng đời cụm 5 nút
├── REPORT.md                            # Báo cáo thiết kế kiến trúc 2 trang (sơ đồ Mermaid & phân tích)
├── requirements.txt                     # Khai báo phụ thuộc (chỉ dùng Python Standard Library)
├── screenshots/
│   ├── lab4_execution_part1.png         # Ảnh chụp màn hình giai đoạn khởi tạo & bầu cử Bully
│   └── lab4_execution_trace.png         # Ảnh chụp màn hình giai đoạn hội tụ Leader P4 & kiểm chứng
└── README.md                            # Tài liệu hướng dẫn và thông tin nộp bài
```

---

### 3. Hướng dẫn cài đặt và chạy chương trình

#### Yêu cầu môi trường
- **Python 3.8+** (không yêu cầu cài đặt thư viện bên thứ ba; chương trình chỉ dùng thư viện chuẩn: `socket`, `threading`, `json`, `time`).

#### Các bước cài đặt & thực thi
1. Clone repository về máy:
   ```bash
   git clone https://github.com/vgh203/INT1405-Lab04-Leader-Election.git
   cd INT1405-Lab04-Leader-Election
   ```
2. (Tùy chọn) Kiểm tra phụ thuộc:
   ```bash
   pip install -r requirements.txt
   ```
3. Chạy chương trình mô phỏng:
   ```bash
   python main.py
   ```
4. Quan sát 4 giai đoạn tự động trên console:
   - **Phase 1:** Khởi tạo 5 node $P_1..P_5$ trên cổng `5001..5005`, kiểm tra trạng thái ban đầu (tất cả trỏ về Leader $P_5$).
   - **Phase 2:** Giả lập sự cố dừng Leader $P_5$ (`crash()`).
   - **Phase 3:** Các node phát hiện timeout Heartbeat, trao đổi `ELECTION` / `OK` theo thuật toán Bully và $P_4$ phát bản tin `COORDINATOR`.
   - **Final State Verification:** Xác nhận toàn bộ node sống ($P_1..P_4$) hội tụ về Leader mới $P_4$ (`TEST PASSED`).

---

### 4. Ảnh chụp màn hình minh chứng chương trình đã chạy

#### 4.1. Khởi tạo cụm 5 nút, giả lập P5 crash và trao đổi bản tin Bully Election
![Lab 04 Execution Part 1](./screenshots/lab4_execution_part1.png)

#### 4.2. Phát bản tin COORDINATOR từ P4 và kiểm chứng trạng thái hội tụ
![Lab 04 Execution Trace](./screenshots/lab4_execution_trace.png)

> Xem thêm báo cáo thiết kế kiến trúc chi tiết tại [`REPORT.md`](./REPORT.md).
