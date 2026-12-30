# Bài tập 09 — Secure RPC & KDC Authentication Proxy Simulator

## (A) Thông tin chung

| Hạng mục | Thông tin chi tiết |
| :--- | :--- |
| **Trường / Khoa** | Khoa Công nghệ Thông tin 2, Học viện Công nghệ Bưu chính Viễn thông - Phân viện Thành phố Hồ Chí Minh |
| **Môn học phần** | INT1405 Hệ thống Phân tán |
| **Mã sinh viên** | `N23DCCN163` |
| **Họ và tên** | Võ Gia Huy |
| **Email trường cung cấp** | `n23dccn163@student.ptithcm.edu.vn` *(tài khoản GitHub tạo repo: `vgh203`)* |
| **Nhóm bài tập** | Group 2 — Midterm Exam Labs (Bài tập cuối Lecture 09) |

---

## (B) Mô tả bài tập, Hướng dẫn cài đặt & Minh chứng thực thi

### 1. Thông tin mô tả bài tập (Chương 09 — Lecture 09: Security Concepts, Slide 39–40)

- **Tên bài tập:** Practical Programming Lab — Secure RPC & KDC Authentication Proxy Simulator.
- **Mục tiêu & Yêu cầu kỹ thuật như đã giao:**
  1. **Kiến trúc 3 tiến trình Socket (Architecture):** Triển khai 3 tiến trình độc lập giao tiếp qua TCP Socket: **KDC Daemon** (`:9001`), **Client App (Alice)**, và **Secure Resource Server (Server_Bob)** (`:9002`).
  2. **Xác thực KDC (KDC Authentication):** Triển khai đầy đủ chuỗi cấp vé và bắt tay xác thực hai chiều theo giao thức **Needham-Schroeder** (`R_A`, `K_AB`, `Ticket_Bob`, thử thách `R_B` / `R_B - 1`).
  3. **Kênh RPC bảo mật (Secure RPC Channel):** Mã hóa toàn bộ payload RPC bằng thuật toán **AES-256-CBC** với khóa phiên $K_{AB}$ và IV ngẫu nhiên.
  4. **Kiểm tra toàn vẹn (Integrity Verification):** Đính kèm mã xác thực **HMAC-SHA256** (Encrypt-then-MAC) cho mọi thông điệp RPC và từ chối mọi gói tin bị giả mạo.
  5. **Chống phát lại (Anti-Replay Protection):** Xác minh mã Nonce duy nhất trên từng gói RPC để phát hiện và chặn đứng các cuộc tấn công phát lại (*Replay Attack*).
- **Sản phẩm bàn giao (Key Deliverables):**
  - Mã nguồn mô phỏng 3 tiến trình + lớp `SecureRPCProxy` + Web/Desktop Dashboard + bộ test `pytest`.
  - Nhật ký thực thi RPC bảo mật và kiểm thử chống tấn công theo mẫu Slide 40.
  - Báo cáo bảo mật ([`REPORT.md`](./REPORT.md)).
- **Thang điểm đánh giá (Grading Rubric — 10 điểm):**
  - KDC Handshake & Ticket Generation: **35%**
  - AES Encryption & HMAC Channel Security: **30%**
  - Nonce Replay Mitigation: **25%**
  - Documentation & Code Structure: **10%**

---

### 2. Cấu trúc thư mục dự án

```text
.
├── common.py                            # Cấu hình địa chỉ/cổng TCP và các khóa bí mật dài hạn (K_A, K_B)
├── crypto_utils.py                      # Tiện ích AES-256-CBC, HMAC-SHA256 và framing gói tin TCP
├── kdc.py                               # Tiến trình KDC Daemon cấp khóa phiên K_AB và Ticket_Bob
├── server.py                            # Tiến trình Secure Resource Server_Bob (AES, HMAC, Anti-Replay)
├── rpc_proxy.py                         # Lớp trừu tượng SecureRPCProxy cho phía Client
├── client.py                            # Ứng dụng khách Alice (kịch bản RPC + Demo Replay & Tampering Attack)
├── run_simulation.py                    # Trình điều phối chạy đồng thời 3 tiến trình và in Trace Log
├── main.py                              # Điểm khởi chạy chính (gọi run_simulation)
├── dashboard.py & templates/index.html  # Web Dashboard tương tác trực quan (Flask)
├── gui_dashboard.py                     # Ứng dụng giao diện Desktop (Tkinter)
├── test_secure_rpc.py                   # Bộ kiểm thử tự động pytest (6 test cases)
├── REPORT.md                            # Báo cáo phân tích bảo mật & mô hình đe dọa
├── requirements.txt                     # Danh sách thư viện cần cài đặt
├── screenshots/
│   ├── lab9_execution_part1.png         # Ảnh chụp màn hình KDC Needham-Schroeder Handshake & Secure RPC
│   ├── lab9_execution_trace.png         # Ảnh chụp màn hình kiểm chứng Anti-Replay & HMAC Tampering
│   └── lab9_pytest_results.png          # Ảnh chụp màn hình kết quả kiểm thử tự động pytest (6/6 PASSED)
└── README.md                            # Tài liệu hướng dẫn và thông tin nộp bài
```

---

### 3. Hướng dẫn cài đặt và chạy chương trình

#### Yêu cầu môi trường
- **Python 3.8+**
- Thư viện: `pycryptodome`, `Flask`, `pytest` (khai báo sẵn trong [`requirements.txt`](./requirements.txt)).

#### Các bước cài đặt & thực thi
1. Clone repository và cài đặt thư viện:
   ```bash
   git clone https://github.com/vgh203/INT1405-Lab09-Secure-RPC-KDC.git
   cd INT1405-Lab09-Secure-RPC-KDC
   pip install -r requirements.txt
   ```
2. **Cách 1 — Chạy kịch bản mô phỏng đầy đủ 3 tiến trình (khớp Slide 40 + Demo chống tấn công):**
   ```bash
   python main.py
   ```
3. **Cách 2 — Chạy bộ kiểm thử tự động (Pytest):**
   ```bash
   python -m pytest -v test_secure_rpc.py
   ```
4. **Cách 3 — Chạy 3 tiến trình trên 3 cửa sổ Terminal độc lập:**
   ```bash
   # Terminal 1:
   python kdc.py
   # Terminal 2:
   python server.py
   # Terminal 3:
   python client.py
   ```
5. **Cách 4 — Mở Web Dashboard tương tác (hoặc Desktop GUI):**
   ```bash
   python dashboard.py      # Truy cập http://127.0.0.1:5000
   # hoặc:
   python gui_dashboard.py
   ```

---

### 4. Ảnh chụp màn hình minh chứng chương trình đã chạy

#### 4.1. Bắt tay Needham-Schroeder KDC, thiết lập kênh AES-CBC + HMAC & thực thi Secure RPC
![Lab 09 Execution Part 1](./screenshots/lab9_execution_part1.png)

#### 4.2. Kiểm chứng phòng chống tấn công Replay Attack & HMAC Tampering
![Lab 09 Execution Trace](./screenshots/lab9_execution_trace.png)

#### 4.3. Kết quả bộ kiểm thử tự động Pytest (6/6 PASSED)
![Lab 09 Pytest Results](./screenshots/lab9_pytest_results.png)

> Xem thêm báo cáo phân tích bảo mật chi tiết tại [`REPORT.md`](./REPORT.md).
