# Bài tập 02 — Communication & Naming Lab (TCP RPC Stub, Chord DHT & DNS)

## (A) Thông tin chung

| Hạng mục | Thông tin chi tiết |
| :--- | :--- |
| **Trường / Khoa** | Khoa Công nghệ Thông tin 2, Học viện Công nghệ Bưu chính Viễn thông - Phân viện Thành phố Hồ Chí Minh |
| **Môn học phần** | INT1405 Hệ thống Phân tán |
| **Mã sinh viên** | `N23DCCN163` |
| **Họ và tên** | Võ Gia Huy |
| **Email trường cung cấp** | `n23dccn163@student.ptithcm.edu.vn` *(tài khoản GitHub tạo repo: `vgh203`)* |
| **Nhóm bài tập** | Group 1 — Attendance Labs (Bài tập cuối Lecture 02) |

---

## (B) Mô tả bài tập, Hướng dẫn cài đặt & Minh chứng thực thi

### 1. Thông tin mô tả bài tập (Chương 02 — Lecture 02: Distributed Communication and Naming)

- **Tên bài tập:** Communication & Naming Lab (RPC / DNS / Chord Flat Naming).
- **Mục tiêu & Yêu cầu kỹ thuật như đã giao:**
  1. **RPC Marshaling Stub & Flat Name Resolution (Chord DHT):** Xây dựng tầng truyền tải TCP JSON RPC (`chord/network.py`) kết hợp bảng băm phân tán Chord sử dụng Finger Table $O(\log N)$ (`chord/node.py`, `chord/finger_table.py`) cho phép đăng ký tên nút, phân giải địa chỉ và gửi tin nhắn ngay cả khi nút đổi địa chỉ IP/cổng.
  2. **Hierarchical DNS Zone & Resolution Trace:** Cấu hình vùng tên miền phân cấp (`Root -> TLD .vn -> Authoritative ptithcm.edu.vn`) với các bản ghi `NS`, `CNAME`, `A` và ghi nhận trace truy vấn phân giải lặp (*Iterative Resolution*).
- **Sản phẩm bàn giao (Key Deliverables):**
  - Mã nguồn TCP RPC Stub, vòng Chord DHT, giao diện Web trực quan và bộ phân giải DNS phân cấp ([`main.py`](./main.py), [`chord/`](./chord/), [`web_app.py`](./web_app.py)).
  - Nhật ký trace RPC đầu-cuối và truy vấn DNS.
  - Báo cáo tóm tắt kiểm chứng ([`REPORT.md`](./REPORT.md)).
- **Thang điểm đánh giá (Grading Rubric):**
  - RPC Stub / DNS Zone Configuration: **40%**
  - Resolution & Query Trace Verification: **40%**
  - Short Lab Summary: **20%**

---

### 2. Cấu trúc thư mục dự án

```text
.
├── chord/
│   ├── config.py                        # Tham số vòng Chord (M=6, RING_SIZE=64, timeout)
│   ├── utils.py                         # Hàm băm SHA-1 & kiểm tra khoảng vòng tròn
│   ├── network.py                       # Tầng TCP JSON RPC stub (4-byte length framing)
│   ├── finger_table.py                  # Cấu trúc Finger Table định tuyến O(log N)
│   └── node.py                          # Lớp ChordNode (join, stabilize, fix_fingers, store, lookup)
├── frontend/index.html                  # Giao diện Web quan sát vòng Chord và bảng Finger Table
├── main.py                              # Kịch bản chạy tự động: 3 nút RPC Chord + đổi cổng + DNS trace
├── run_node.py & run_client.py          # Chế độ chạy từng nút và client tương tác trên nhiều terminal
├── web_app.py                           # Máy chủ Web UI (Flask)
├── REPORT.md                            # Báo cáo phân tích RPC marshaling, Chord DHT và DNS
├── requirements.txt                     # Danh sách thư viện cần thiết
├── screenshots/
│   └── lab2_rpc_chord_dns_trace.png     # Ảnh chụp màn hình thực thi TCP RPC, Chord DHT & DNS trace
└── README.md                            # Tài liệu hướng dẫn và thông tin nộp bài
```

---

### 3. Hướng dẫn cài đặt và chạy chương trình

#### Yêu cầu môi trường
- **Python 3.8+**
- Thư viện: `Flask` (chỉ cần khi mở Web UI `web_app.py`; chạy `main.py` chỉ dùng thư viện chuẩn).

#### Các bước cài đặt & thực thi
1. Clone repository và cài đặt thư viện:
   ```bash
   git clone https://github.com/vgh203/INT1405-Lab02-RPC-Chord-DNS.git
   cd INT1405-Lab02-RPC-Chord-DNS
   pip install -r requirements.txt
   ```
2. **Cách 1 — Chạy kịch bản kiểm chứng tự động TCP RPC + Chord DHT + DNS:**
   ```bash
   python main.py
   ```
3. **Cách 2 — Chạy giao diện Web trực quan vòng Chord:**
   ```bash
   python web_app.py
   ```
   Sau đó mở trình duyệt tại `http://127.0.0.1:5000`.
4. **Cách 3 — Chạy thủ công nhiều tiến trình trên các Terminal riêng:**
   ```bash
   # Terminal 1:
   python run_node.py --port 5001 --name alice
   # Terminal 2:
   python run_node.py --port 5002 --name bob --join-ip 127.0.0.1 --join-port 5001
   # Terminal 3:
   python run_client.py --connect-port 5001
   ```

---

### 4. Ảnh chụp màn hình minh chứng chương trình đã chạy

![Lab 02 TCP RPC, Chord DHT and DNS Trace](./screenshots/lab2_rpc_chord_dns_trace.png)

> Xem thêm báo cáo tóm tắt kiểm chứng tại [`REPORT.md`](./REPORT.md).
