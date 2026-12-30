# Bài tập 07 — Client-Centric Session Proxy Simulator

## (A) Thông tin chung

| Hạng mục | Thông tin chi tiết |
| :--- | :--- |
| **Trường / Khoa** | Khoa Công nghệ Thông tin 2, Học viện Công nghệ Bưu chính Viễn thông - Phân viện Thành phố Hồ Chí Minh |
| **Môn học phần** | INT1405 Hệ thống Phân tán |
| **Mã sinh viên** | `N23DCCN163` |
| **Họ và tên** | Võ Gia Huy |
| **Email trường cung cấp** | `n23dccn163@student.ptithcm.edu.vn` *(tài khoản GitHub tạo repo: `vgh203`)* |
| **Nhóm bài tập** | Group 1 — Attendance Labs (Bài tập cuối Lecture 07) |

---

## (B) Mô tả bài tập, Hướng dẫn cài đặt & Minh chứng thực thi

### 1. Thông tin mô tả bài tập (Chương 07 — Lecture 07: Consistency Models, Slide 37–38)

- **Tên bài tập:** Client-Centric Session Proxy Simulator.
- **Mục tiêu & Yêu cầu kỹ thuật như đã giao:**
  1. **Kiến trúc Proxy & 3 Bản sao (`S1, S2, S3`):** Xây dựng tầng `ClientSessionProxy` đứng giữa ứng dụng client và 3 kho dữ liệu bản sao, theo dõi hai vector phiên `V_read` và `V_write` theo từng phiên người dùng.
  2. **Đảm bảo Read-Your-Writes & Monotonic Reads:** Trước khi cho phép thực thi lệnh đọc tại một bản sao đích, Proxy đối chiếu đồng hồ vector của bản sao đó với `V_write` và `V_read` của client.
  3. **Phục hồi bản sao cũ (Stale Replica Write-Set Fetching):** Khi client chuyển sang bản sao bị chậm (`S2` hoặc `S3`), Proxy tạm chặn lệnh đọc, kéo tập bản ghi còn thiếu (`Write-Set`) từ bản sao mới hơn về đồng bộ rồi mới trả dữ liệu nhất quán cho client.
- **Sản phẩm bàn giao (Key Deliverables):**
  - Mã nguồn Proxy & Replica ([`proxy.py`](./proxy.py), [`replica.py`](./replica.py), [`main.py`](./main.py)).
  - Nhật ký phục hồi bản sao cũ khớp kịch bản Lecture 07 Slide 38.
  - Báo cáo thiết kế ([`REPORT.md`](./REPORT.md)).
- **Thang điểm đánh giá (Grading Rubric):**
  - Session Vector Tracking & Validation Logic: **40%**
  - Monotonic Reads & Read-Your-Writes Enforcement: **30%**
  - Stale Replica Write-Set Fetching & Recovery: **20%**
  - Design Report: **10%**

---

### 2. Cấu trúc thư mục dự án

```text
.
├── replica.py                           # Lớp ServerReplica quản lý kho Key-Value, Vector Clock và write_log
├── proxy.py                             # Lớp ClientSessionProxy kiểm tra V_write/V_read và kéo write-set phục hồi
├── main.py                              # Kịch bản kiểm thử Read-Your-Writes (Slide 38) và Monotonic Reads
├── REPORT.md                            # Báo cáo thiết kế kiến trúc Session Proxy
├── requirements.txt                     # Khai báo phụ thuộc (chỉ dùng Python Standard Library)
├── screenshots/
│   ├── lab7_proxy_part1.png             # Ảnh chụp màn hình kiểm thử Read-Your-Writes (S1 -> S2)
│   └── lab7_proxy_trace.png             # Ảnh chụp màn hình kiểm thử Monotonic Reads (S1 -> S3) & tổng kết
└── README.md                            # Tài liệu hướng dẫn và thông tin nộp bài
```

---

### 3. Hướng dẫn cài đặt và chạy chương trình

#### Yêu cầu môi trường
- **Python 3.8+** (chỉ sử dụng thư viện chuẩn Python).

#### Các bước cài đặt & thực thi
1. Clone repository về máy:
   ```bash
   git clone https://github.com/vgh203/INT1405-Lab07-Client-Centric-Proxy.git
   cd INT1405-Lab07-Client-Centric-Proxy
   ```
2. Chạy kịch bản kiểm thử mô phỏng:
   ```bash
   python main.py
   ```
   Quan sát 2 kịch bản tự động:
   - **Test 1 (Read-Your-Writes):** Client ghi `Profile Name = 'Alice'` vào `S1`, đọc ngay tại `S2` (đang ở `(0,0,0)`) $\to$ Proxy kéo `W1` sang `S2` và trả `'Alice'`.
   - **Test 2 (Monotonic Reads):** Client đọc `'Online'` tại `S1` (`(2,0,0)`), chuyển vùng sang `S3` (đang ở `(0,0,0)`) $\to$ Proxy kéo `W1, W_Ext_1` sang `S3` và giữ đúng thứ tự đọc đơn điệu.

---

### 4. Ảnh chụp màn hình minh chứng chương trình đã chạy

#### 4.1. Kiểm chứng Read-Your-Writes & đồng bộ bản sao cũ S2 (Phần 1)
![Lab 07 Session Proxy Part 1](./screenshots/lab7_proxy_part1.png)

#### 4.2. Kiểm chứng Monotonic Reads trên S3 & tổng kết trạng thái 3 bản sao (Phần 2)
![Lab 07 Session Proxy Trace](./screenshots/lab7_proxy_trace.png)

> Xem thêm sơ đồ luồng và phân tích thiết kế tại [`REPORT.md`](./REPORT.md).
