# Bài tập 05 — Two-Phase Commit (2PC) Simulator with WAL & Crash Recovery

## (A) Thông tin chung

| Hạng mục | Thông tin chi tiết |
| :--- | :--- |
| **Trường / Khoa** | Khoa Công nghệ Thông tin 2, Học viện Công nghệ Bưu chính Viễn thông - Phân viện Thành phố Hồ Chí Minh |
| **Môn học phần** | INT1405 Hệ thống Phân tán |
| **Mã sinh viên** | `N23DCCN163` |
| **Họ và tên** | Võ Gia Huy |
| **Email trường cung cấp** | `n23dccn163@student.ptithcm.edu.vn` *(tài khoản GitHub tạo repo: `vgh203`)* |
| **Nhóm bài tập** | Group 2 — Midterm Exam Labs (Bài tập cuối Lecture 05) |

---

## (B) Mô tả bài tập, Hướng dẫn cài đặt & Minh chứng thực thi

### 1. Thông tin mô tả bài tập (Chương 05 — Lecture 05: Transactions and Fault Tolerance, Slide 53–54)

- **Tên bài tập:** Practical Programming Lab — Two-Phase Commit (2PC) Simulator.
- **Mục tiêu & Yêu cầu kỹ thuật như đã giao:**
  1. **Kiến trúc mạng (Architecture):** Triển khai **1 Coordinator Socket Server** (cổng `6000`) và **3 Participant Socket Servers** độc lập $P_1, P_2, P_3$ (cổng `6001, 6002, 6003`).
  2. **Giao thức 2PC & Máy trạng thái (2PC Protocol & State Machines):** Thực thi đầy đủ Pha 1 (`VOTE_REQUEST` $\to$ `VOTE_COMMIT` / `VOTE_ABORT`) và Pha 2 (`GLOBAL_COMMIT` / `GLOBAL_ABORT` + `ACK`).
  3. **Lưu trữ bền vững (Stable Storage — Write-Ahead Logging):** Ghi nối đồng bộ mọi chuyển đổi trạng thái xuống tệp WAL cục bộ (`wal_coordinator.log`, `wal_p1.log`, `wal_p2.log`, `wal_p3.log`) kèm `flush()` + `os.fsync()` trước khi gửi bản tin qua mạng.
  4. **Bơm lỗi & Phục hồi sau sự cố (Failure Injection & Reboot Log Recovery):** Mô phỏng tình huống Participant từ chối (`VOTE_ABORT` do lock conflict) và tình huống Participant bị sập ngay sau trạng thái `PREPARED`, sau đó khởi động lại đọc tệp WAL và gửi `DECISION_QUERY` tới Coordinator để phục hồi nhất quán.
- **Sản phẩm bàn giao (Key Deliverables):**
  - Mã nguồn Coordinator, Participant và WAL ([`coordinator.py`](./coordinator.py), [`participant.py`](./participant.py), [`wal.py`](./wal.py), [`main.py`](./main.py)).
  - Dữ liệu tệp WAL log mẫu sinh ra khi chạy ([`sample_wal_logs/`](./sample_wal_logs/)).
  - Nhật ký kiểm thử bơm lỗi & phục hồi (Failure Injection Trace).
  - Báo cáo thiết kế ([`REPORT.md`](./REPORT.md)).
- **Thang điểm đánh giá (Grading Rubric — 10 điểm):**
  - 2PC Protocol & State Machines: **40%**
  - Stable Storage Write-Ahead Logging: **30%**
  - Failure Injection & Log Recovery Test: **20%**
  - Design Report & Documentation: **10%**

---

### 2. Cấu trúc thư mục dự án

```text
.
├── wal.py                               # Lớp WriteAheadLog ghi/đọc đồng bộ bền vững với os.fsync()
├── participant.py                       # Lớp Participant (TCP server, WAL, xử lý vote, crash & recovery)
├── coordinator.py                       # Lớp Coordinator (điều phối 2PC, multicast, WAL, DECISION_QUERY)
├── main.py                              # Bộ kiểm thử tự động 3 kịch bản: Commit, Abort, Crash-Recovery
├── REPORT.md                            # Báo cáo thiết kế kiến trúc và phân tích phục hồi sự cố
├── requirements.txt                     # Khai báo phụ thuộc (chỉ dùng Python Standard Library)
├── sample_wal_logs/                     # Dữ liệu mẫu các tệp WAL thực tế sinh sau khi chạy
│   ├── wal_coordinator.log
│   ├── wal_p1.log
│   ├── wal_p2.log
│   └── wal_p3.log
├── screenshots/
│   ├── lab5_execution_part1.png         # Ảnh chụp màn hình Scenario 1 (Commit) & Scenario 2 (Abort)
│   ├── lab5_execution_trace.png         # Ảnh chụp màn hình Scenario 3 (Crash & WAL Recovery)
│   └── lab5_wal_logs.png                # Ảnh chụp màn hình nội dung các tệp WAL bền vững
└── README.md                            # Tài liệu hướng dẫn và thông tin nộp bài
```

---

### 3. Hướng dẫn cài đặt và chạy chương trình

#### Yêu cầu môi trường
- **Python 3.8+** (chỉ sử dụng thư viện chuẩn: `socket`, `threading`, `json`, `os`, `time`).

#### Các bước cài đặt & thực thi
1. Clone repository về máy:
   ```bash
   git clone https://github.com/vgh203/INT1405-Lab05-Two-Phase-Commit.git
   cd INT1405-Lab05-Two-Phase-Commit
   ```
2. (Tùy chọn) Kiểm tra phụ thuộc:
   ```bash
   pip install -r requirements.txt
   ```
3. Chạy bộ kiểm thử tự động cả 3 kịch bản:
   ```bash
   python main.py
   ```
4. Kết quả thực thi:
   - **Scenario 1 (`Tx 101` — Normal Commit):** Toàn bộ $P_1, P_2, P_3$ bỏ phiếu `VOTE_COMMIT` $\to$ `GLOBAL_COMMIT`.
   - **Scenario 2 (`Tx 102` — Abort on Lock Conflict):** $P_3$ từ chối (`VOTE_ABORT`) $\to$ `GLOBAL_ABORT`, rollback sạch sẽ trên toàn cụm.
   - **Scenario 3 (`Tx 103` — Crash & WAL Recovery):** $P_2$ bị crash sau khi ghi `PREPARED`, khởi động lại đọc `wal_p2.log`, gửi `DECISION_QUERY` lên Coordinator và cập nhật lại trạng thái `COMMITTED`.
   - Các tệp WAL mới nhất được ghi đồng bộ tại thư mục `./data/` (bản mẫu sẵn có tại `./sample_wal_logs/`).

---

### 4. Ảnh chụp màn hình minh chứng chương trình đã chạy

#### 4.1. Thực thi kịch bản 2PC — Phần 1 (Normal Commit Tx 101 & Lock Conflict Abort Tx 102)
![Lab 05 Execution Part 1](./screenshots/lab5_execution_part1.png)

#### 4.2. Thực thi kịch bản 2PC — Phần 2 (Participant P2 Crash & WAL Reboot Recovery Tx 103)
![Lab 05 Execution Trace](./screenshots/lab5_execution_trace.png)

#### 4.3. Dữ liệu tệp nhật ký bền vững Write-Ahead Log (`wal_*.log`)
![Lab 05 WAL Logs](./screenshots/lab5_wal_logs.png)

> Xem thêm báo cáo thiết kế chi tiết tại [`REPORT.md`](./REPORT.md).
