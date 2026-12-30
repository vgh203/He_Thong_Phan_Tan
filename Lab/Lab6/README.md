# Bài tập 06 — Quorum-Based Key-Value Store (Gifford Voting Rules)

## (A) Thông tin chung

| Hạng mục | Thông tin chi tiết |
| :--- | :--- |
| **Trường / Khoa** | Khoa Công nghệ Thông tin 2, Học viện Công nghệ Bưu chính Viễn thông - Phân viện Thành phố Hồ Chí Minh |
| **Môn học phần** | INT1405 Hệ thống Phân tán |
| **Mã sinh viên** | `N23DCCN163` |
| **Họ và tên** | Võ Gia Huy |
| **Email trường cung cấp** | `n23dccn163@student.ptithcm.edu.vn` *(tài khoản GitHub tạo repo: `vgh203`)* |
| **Nhóm bài tập** | Group 1 — Attendance Labs (Bài tập cuối Lecture 06) |

---

## (B) Mô tả bài tập, Hướng dẫn cài đặt & Minh chứng thực thi

### 1. Thông tin mô tả bài tập (Chương 06 — Lecture 06: Consistency and Replication, Slide 37–38)

- **Tên bài tập:** Quorum-Based Key-Value Store (Voting Rules).
- **Mục tiêu & Yêu cầu kỹ thuật như đã giao:**
  1. **Kiểm định bất đẳng thức Quorum Gifford:** Triển khai bộ kiểm tra tự động hai điều kiện giao nhau trên cụm $N$ bản sao:
     - **Rule 1 (Read–Write Overlap):** $N_R + N_W > N$
     - **Rule 2 (Write–Write Overlap):** $N_W > N / 2$
  2. **Kiểm thử các cấu hình đọc/ghi và khả năng chịu lỗi:** Mô phỏng cấu hình **Read-Heavy** ($N=5, N_R=1, N_W=5$), **Balanced Majority** ($N=5, N_R=3, N_W=3$), **Write-Conservative** ($N=5, N_R=4, N_W=3$), cấu hình **không hợp lệ** ($N_R=2, N_W=2$ gây lỗi *Stale Read*) và thử nghiệm chịu lỗi khi 2 hoặc 3 bản sao ngừng hoạt động.
- **Sản phẩm bàn giao (Key Deliverables):**
  - Bộ kiểm định quy tắc Gifford và kho Key-Value mô phỏng ([`quorum_store.py`](./quorum_store.py), [`main.py`](./main.py), [`test_lab6.py`](./test_lab6.py)).
  - Nhật ký console thể hiện rõ từng cấu hình hợp lệ/không hợp lệ và giới hạn chịu lỗi.
  - Báo cáo kỹ thuật ([`REPORT.md`](./REPORT.md)).
- **Thang điểm đánh giá (Grading Rubric):**
  - Gifford Quorum Inequality Validation: **45%**
  - Read/Write Configuration & Crash-Tolerance Tests: **35%**
  - Documentation & Trace Output: **20%**

---

### 2. Cấu trúc thư mục dự án

```text
.
├── quorum_store.py                      # Hàm validate_gifford_quorum, lớp ReplicaNode và QuorumKVStore
├── main.py                              # Kịch bản kiểm thử tự động 4 nhóm cấu hình & chịu lỗi crash
├── test_lab6.py                         # Bộ kiểm thử tự động pytest (6 test cases)
├── REPORT.md                            # Báo cáo phân tích toán học các cấu hình Quorum (N=5)
├── requirements.txt                     # Danh sách thư viện kiểm thử (pytest)
├── screenshots/
│   ├── lab6_quorum_trace.png            # Ảnh chụp màn hình đầy đủ 4 nhóm kịch bản kiểm định Quorum
│   └── lab6_pytest_results.png          # Ảnh chụp màn hình kết quả pytest (6/6 PASSED)
└── README.md                            # Tài liệu hướng dẫn và thông tin nộp bài
```

---

### 3. Hướng dẫn cài đặt và chạy chương trình

#### Yêu cầu môi trường
- **Python 3.8+**
- Thư viện: `pytest` (tùy chọn, dùng cho bộ test tự động; chạy `main.py` chỉ dùng thư viện chuẩn).

#### Các bước cài đặt & thực thi
1. Clone repository và cài đặt `pytest`:
   ```bash
   git clone https://github.com/vgh203/INT1405-Lab06-Quorum-Voting.git
   cd INT1405-Lab06-Quorum-Voting
   pip install -r requirements.txt
   ```
2. **Cách 1 — Chạy kịch bản mô phỏng & kiểm định cấu hình Quorum:**
   ```bash
   python main.py
   ```
3. **Cách 2 — Chạy bộ kiểm thử tự động Pytest:**
   ```bash
   python -m pytest -v test_lab6.py
   ```

---

### 4. Ảnh chụp màn hình minh chứng chương trình đã chạy

#### 4.1. Thực thi kiểm định quy tắc Gifford, cấu hình Read-Heavy / Balanced / Invalid & chịu lỗi
![Lab 06 Quorum Trace](./screenshots/lab6_quorum_trace.png)

#### 4.2. Kết quả bộ kiểm thử tự động Pytest (6/6 PASSED)
![Lab 06 Pytest Results](./screenshots/lab6_pytest_results.png)

> Xem thêm bảng phân tích chi tiết tại [`REPORT.md`](./REPORT.md).
