# Bài tập 10 — Secure Group Multicast & ABAC Policy Simulator (LKH & AES-256-GCM)

## (A) Thông tin chung

| Hạng mục | Thông tin chi tiết |
| :--- | :--- |
| **Trường / Khoa** | Khoa Công nghệ Thông tin 2, Học viện Công nghệ Bưu chính Viễn thông - Phân viện Thành phố Hồ Chí Minh |
| **Môn học phần** | INT1405 Hệ thống Phân tán |
| **Mã sinh viên** | `N23DCCN163` |
| **Họ và tên** | Võ Gia Huy |
| **Email trường cung cấp** | `n23dccn163@student.ptithcm.edu.vn` *(tài khoản GitHub tạo repo: `vgh203`)* |
| **Nhóm bài tập** | Group 2 — Midterm Exam Labs (Bài tập cuối Lecture 10) |

---

## (B) Mô tả bài tập, Hướng dẫn cài đặt & Minh chứng thực thi

### 1. Thông tin mô tả bài tập (Chương 10 — Lecture 10: Security Mechanisms, Slide 36–40)

- **Tên bài tập:** Practical Lab — Secure Group Multicast & ABAC Policy Simulator.
- **Mục tiêu & Yêu cầu kỹ thuật như đã giao:**
  1. **Cây khóa nhị phân LKH (Logical Key Hierarchy):** Xây dựng Key Graph Controller quản lý cây khóa nhị phân ($N = 8$ thành viên, bậc $d = 2$, chiều cao $h = 3$, 15 nút) thực hiện tái tạo khóa động (*Dynamic Rekeying*) với chi phí $O(\log N)$:
     - **Join (Forward Secrecy):** Phát $h = 3$ khối khóa mã hóa; thành viên mới gia nhập (`CLIENT_3`) không thể giải mã các bản tin đã gửi trước đó.
     - **Leave (Backward Secrecy):** Phát $d \times h = 6$ khối khóa mã hóa; thành viên rời nhóm (`CLIENT_7`) bị thu hồi quyền và không thể giải mã các bản tin mới.
  2. **Mã hóa Multicast AES-256-GCM:** Mã hóa và xác thực toàn bộ payload multicast bằng khóa nhóm gốc (*Root Group Key* $K_0$).
  3. **Bộ máy chính sách ABAC (ABAC Policy Engine):** Kiểm tra thuộc tính Subject, Action và Time trước khi phát bản tin theo quy tắc:
     `ALLOW IF Client.Role == 'Publisher' AND Time >= 08:00 AND Time <= 18:00`.
  4. **Kiến trúc Client–Server qua Socket & Nhật ký Trace Log:** Ghi nhận đầy đủ luồng trao đổi bản tin rekey $O(\log N)$ và kiểm chứng Checklist (Slide 39).
- **Sản phẩm bàn giao (Key Deliverables):**
  - Mã nguồn Key Server, Group Client, LKH Tree, ABAC Engine, Web Dashboard và bộ test `pytest`.
  - Nhật ký kiểm chứng Forward/Backward Secrecy & ABAC khớp Slide 39.
  - Báo cáo thiết kế ([`REPORT.md`](./REPORT.md)).
- **Thang điểm đánh giá (Grading Rubric — 10 điểm):**
  - LKH Binary Tree & Rekeying Logic: **35%**
  - AES Multicast Encryption & Decryption: **30%**
  - ABAC Policy Engine Evaluation: **25%**
  - Code Structure & Design Report: **10%**

---

### 2. Cấu trúc thư mục dự án

```text
.
├── crypto_utils.py                      # Sinh khóa 256-bit, mã hóa/giải mã xác thực AES-256-GCM
├── lkh_tree.py                          # Cấu trúc cây nhị phân LKH (d=2, N=8, h=3) & thuật toán Join/Leave
├── abac_engine.py                       # Bộ máy đánh giá chính sách ABAC (Role + Time Window)
├── server.py                            # Tiến trình Key Server (TCP Socket + Key Graph Controller)
├── client.py                            # Tiến trình Group Client quản lý đường dẫn khóa & giải mã multicast
├── simulation.py                        # Kịch bản mô phỏng & Verification Checklist (Slide 39)
├── main.py                              # Điểm khởi chạy chính
├── test_lab10.py                        # Bộ kiểm thử tự động pytest (7 test cases)
├── dashboard/                           # Web Dashboard trực quan hóa cây SVG LKH & bảng điều khiển ABAC
├── REPORT.md                            # Báo cáo thiết kế kỹ thuật & đánh giá an toàn
├── requirements.txt                     # Danh sách thư viện cần cài đặt
├── screenshots/
│   ├── lab10_execution_part1.png        # Ảnh chụp màn hình LKH Join (3 blocks), Leave (6 blocks) & Multicast
│   ├── lab10_execution_trace.png        # Ảnh chụp màn hình Verification Checklist (4/4 PASSED)
│   └── lab10_pytest_results.png         # Ảnh chụp màn hình kết quả kiểm thử pytest (7/7 PASSED)
└── README.md                            # Tài liệu hướng dẫn và thông tin nộp bài
```

---

### 3. Hướng dẫn cài đặt và chạy chương trình

#### Yêu cầu môi trường
- **Python 3.8+**
- Thư viện: `cryptography`, `Flask`, `Flask-Cors`, `pytest` (khai báo trong [`requirements.txt`](./requirements.txt)).

#### Các bước cài đặt & thực thi
1. Clone repository và cài đặt thư viện:
   ```bash
   git clone https://github.com/vgh203/INT1405-Lab10-Secure-Multicast-LKH.git
   cd INT1405-Lab10-Secure-Multicast-LKH
   pip install -r requirements.txt
   ```
2. **Cách 1 — Chạy kịch bản mô phỏng chuẩn & Verification Checklist (khớp Slide 39):**
   ```bash
   python main.py
   ```
3. **Cách 2 — Chạy bộ kiểm thử tự động (Pytest):**
   ```bash
   python -m pytest -v test_lab10.py
   ```
4. **Cách 3 — Khởi chạy Web Dashboard trực quan sơ đồ cây LKH:**
   ```bash
   python dashboard/app.py
   ```
   Mở trình duyệt tại `http://127.0.0.1:5000`.
5. **Cách 4 — Chạy độc lập qua TCP Socket trên nhiều Terminal:**
   ```bash
   # Terminal 1 (Key Server):
   python server.py --port 9999
   # Terminal 2 (Client Publisher):
   python client.py --id CLIENT_1 --role Publisher --port 9999
   # Terminal 3 (Client Join):
   python client.py --id CLIENT_3 --role Subscriber --action join --port 9999
   ```

---

### 4. Ảnh chụp màn hình minh chứng chương trình đã chạy

#### 4.1. Khởi tạo cây LKH (N=8, h=3), Dynamic Join/Leave Rekeying & Multicast AES-256-GCM
![Lab 10 Execution Part 1](./screenshots/lab10_execution_part1.png)

#### 4.2. Kiểm chứng Forward/Backward Secrecy & ABAC Verification Checklist (Slide 39)
![Lab 10 Execution Trace](./screenshots/lab10_execution_trace.png)

#### 4.3. Kết quả bộ kiểm thử tự động Pytest (7/7 PASSED)
![Lab 10 Pytest Results](./screenshots/lab10_pytest_results.png)

> Xem thêm báo cáo thiết kế kỹ thuật chi tiết tại [`REPORT.md`](./REPORT.md).
