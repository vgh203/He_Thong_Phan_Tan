# Bài tập 08 — Distributed Gossip Protocol & Quorum Key-Value Store Simulator

## (A) Thông tin chung

| Hạng mục | Thông tin chi tiết |
| :--- | :--- |
| **Trường / Khoa** | Khoa Công nghệ Thông tin 2, Học viện Công nghệ Bưu chính Viễn thông - Phân viện Thành phố Hồ Chí Minh |
| **Môn học phần** | INT1405 Hệ thống Phân tán |
| **Mã sinh viên** | `N23DCCN163` |
| **Họ và tên** | Võ Gia Huy |
| **Email trường cung cấp** | `n23dccn163@student.ptithcm.edu.vn` *(tài khoản GitHub tạo repo: `vgh203`)* |
| **Nhóm bài tập** | Group 2 — Midterm Exam Labs (Bài tập cuối Lecture 08) |

---

## (B) Mô tả bài tập, Hướng dẫn cài đặt & Minh chứng thực thi

### 1. Thông tin mô tả bài tập (Chương 08 — Lecture 08: Consistency Protocols and Quorum Systems, Slide 36–38)

- **Tên bài tập:** Practical Lab Assignment — Distributed Gossip Protocol & Quorum Key-Value Store Simulator.
- **Mục tiêu & Yêu cầu kỹ thuật như đã giao:**
  1. **Kiến trúc (Architecture):** Khởi tạo **5 tiến trình Replica Server độc lập** ($S_1..S_5$) giao tiếp qua TCP/UDP Sockets (cổng `9001..9005`). Cấu trúc bộ nhớ Key-Value tại mỗi nút: `key -> {value, version_number, is_tombstone}`.
  2. **Bỏ phiếu Quorum Gifford (Gifford's Quorum Voting):** Hỗ trợ cấu hình ngưỡng đọc $N_R$ và ghi $N_W$ thỏa quy tắc giao nhau $N_R + N_W > N$ và $N_W > N/2$; thao tác đọc kiểm tra số phiên bản từ nhóm đọc và trả về đối tượng có **version cao nhất**.
  3. **Đồng bộ Push-Pull Anti-Entropy Gossip:** Mỗi replica chạy luồng nền định kỳ **mỗi 2 giây**, chọn ngẫu nhiên một peer để trao đổi đồng bộ trạng thái hai chiều (Push-Pull Anti-Entropy).
  4. **Xử lý xóa phân tán bằng Tombstones (Death Certificates):** Xóa dữ liệu bằng cách ghi bản ghi đánh dấu `is_tombstone = True` với version tăng lên và lan truyền qua Gossip để toàn cụm hội tụ mà không xảy ra nghịch lý hồi sinh dữ liệu cũ.
- **Sản phẩm bàn giao (Key Deliverables):**
  - Mã nguồn Replica & Client Proxy ([`gossip.py`](./gossip.py), [`main.py`](./main.py)).
  - Nhật ký hội tụ Anti-Entropy & Tombstone Trace Log khớp Slide 38.
  - Báo cáo thiết kế ([`REPORT.md`](./REPORT.md)).
- **Thang điểm đánh giá (Grading Rubric — 10 điểm):**
  - Gifford Quorum Voting Implementation: **35%**
  - Anti-Entropy Sync Logic: **30%**
  - Tombstone Handling: **25%**
  - Documentation & Design Report: **10%**

---

### 2. Cấu trúc thư mục dự án

```text
.
├── gossip.py                            # Lõi 5 Replica TCP Server, Gifford Quorum, Push-Pull Gossip & Web Dashboard
├── main.py                              # Kịch bản kiểm thử tự động Console Trace khớp Slide 38
├── REPORT.md                            # Báo cáo thiết kế kiến trúc Quorum, Anti-Entropy & Tombstones
├── requirements.txt                     # Khai báo phụ thuộc (chỉ dùng Python Standard Library)
├── screenshots/
│   ├── lab8_execution_part1.png         # Ảnh chụp màn hình Quorum Write/Read, Anti-Entropy & Tombstone
│   └── lab8_execution_trace.png         # Ảnh chụp màn hình kết quả hội tụ 5/5 Replica (TEST PASSED)
└── README.md                            # Tài liệu hướng dẫn và thông tin nộp bài
```

---

### 3. Hướng dẫn cài đặt và chạy chương trình

#### Yêu cầu môi trường
- **Python 3.8+** (không yêu cầu thư viện bên thứ ba; dùng hoàn toàn thư viện chuẩn Python).

#### Các bước cài đặt & thực thi
1. Clone repository về máy:
   ```bash
   git clone https://github.com/vgh203/INT1405-Lab08-Gossip-Quorum.git
   cd INT1405-Lab08-Gossip-Quorum
   ```
2. (Tùy chọn) Kiểm tra phụ thuộc:
   ```bash
   pip install -r requirements.txt
   ```
3. **Cách 1 — Chạy kiểm thử tự động trên Console (khớp kịch bản Slide 38):**
   ```bash
   python main.py
   ```
   Chương trình tự khởi chạy 5 tiến trình $S_1..S_5$, thực hiện ghi Quorum `Write key='user1' val='Bob' (NW=3)`, chờ lan truyền Push-Pull Anti-Entropy tới $S_4, S_5$, sau đó thực hiện `Delete key='user1'` bằng Tombstone (`Ver 2`) và kiểm chứng 5/5 nút hội tụ hoàn toàn.
4. **Cách 2 — Khởi chạy Web Dashboard trực quan:**
   ```bash
   python gossip.py --port 8080
   ```
   Mở trình duyệt tại `http://localhost:8080` để cấu hình $N_R, N_W$, thực hiện Write/Read/Delete, mô phỏng crash/recover nút và quan sát trạng thái bộ nhớ từng replica theo thời gian thực.

---

### 4. Ảnh chụp màn hình minh chứng chương trình đã chạy

#### 4.1. Quorum Write (NW=3), Quorum Read (NR=3), Anti-Entropy Gossip & Xóa Tombstone
![Lab 08 Execution Part 1](./screenshots/lab8_execution_part1.png)

#### 4.2. Kiểm chứng trạng thái hội tụ trên cả 5 Replica (S1..S5)
![Lab 08 Execution Trace](./screenshots/lab8_execution_trace.png)

> Xem thêm báo cáo thiết kế chi tiết tại [`REPORT.md`](./REPORT.md).
