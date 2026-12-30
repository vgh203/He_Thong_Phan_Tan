# BÁO CÁO THIẾT KẾ KIẾN TRÚC — LAB 08: DISTRIBUTED GOSSIP & QUORUM KV STORE SIMULATOR

- **Trường:** Khoa Công nghệ Thông tin 2, Học viện Công nghệ Bưu chính Viễn thông - Phân viện Thành phố Hồ Chí Minh
- **Môn học phần:** INT1405 Hệ thống Phân tán
- **Sinh viên thực hiện:** Võ Gia Huy — **MSSV:** `N23DCCN163` — **Email:** `n23dccn163@student.ptithcm.edu.vn`
- **Chương / Bài giảng:** Lecture 08 — Consistency Protocols and Quorum Systems (Slide 36–38)

---

## 1. Kiến trúc hệ thống (5 Replicas + Client Proxy)

Hệ thống khởi chạy **5 tiến trình Replica độc lập** ($S_1..S_5$) thông qua `multiprocessing.Process`, mỗi tiến trình vận hành một máy chủ TCP Socket đa luồng lắng nghe trên các cổng `9001..9005`.

- **Cấu trúc lưu trữ Key-Value trong RAM mỗi Replica:**
  ```json
  "user1": {
    "value": "Bob",
    "version": 1,
    "is_tombstone": false,
    "ts": 1735550000.12
  }
  ```
- **Client Coordinator (`Cluster`):** Tiếp nhận thao tác `Write`, `Read`, `Delete` với tham số cấu hình linh hoạt $N_R, N_W$, hỗ trợ chế độ chạy tự động trên Console (`main.py`) và Web Dashboard trực quan (`gossip.py --port 8080`).

---

## 2. Cơ chế bỏ phiếu đại biểu Gifford's Quorum Voting

Với cụm $N = 5$ bản sao, hệ thống kiểm chứng 2 bất đẳng thức nền tảng của Gifford (1979):

1. **Quy tắc giao nhau Đọc–Ghi (Read-Write Overlap):**
   $$N_R + N_W > N \quad (\text{ví dụ } 3 + 3 = 6 > 5)$$
   Đảm bảo tập $N_R$ bản sao tham gia đọc luôn giao ít nhất 1 nút với tập $N_W$ bản sao vừa ghi thành công. Client Proxy so sánh `version` của tất cả các bản sao phản hồi và trả về bản ghi có **version cao nhất**, loại bỏ hiện tượng đọc dữ liệu cũ (*Stale Read*).
2. **Quy tắc giao nhau Ghi–Ghi (Write-Write Overlap):**
   $$N_W > \frac{N}{2} \quad (\text{ví dụ } 3 > 2.5)$$
   Đảm bảo hai phép ghi đồng thời luôn có bản sao chung để cấp số phiên bản tăng dần nghiêm ngặt (`max_version + 1`), ngăn chặn xung đột phân tách cụm (*Split-Brain*).

---

## 3. Đồng bộ phản Entropy (Push-Pull Anti-Entropy Gossip)

Sau một phép ghi với $N_W = 3$ (trên $S_1, S_2, S_3$), hai bản sao còn lại ($S_4, S_5$) tạm thời bị cũ (`Ver 0`). Để đạt **Tính nhất quán cuối cùng (Eventual Consistency)**:

- Mỗi replica chạy một luồng nền định kỳ mỗi **2 giây** (`GOSSIP_INTERVAL = 2.0s`).
- Tại mỗi chu kỳ, replica chọn ngẫu nhiên một nút ngang hàng (*peer*) và gửi toàn bộ bảng dữ liệu của mình qua thông điệp `GOSSIP_SYNC` (**Push**), đồng thời nhận lại bảng dữ liệu của nút đối tác (**Pull**).
- Hàm hợp nhất (`merge_store`) so sánh từng khóa theo thứ tự từ điển `(version, is_tombstone)`: bản ghi có phiên bản cao hơn luôn ghi đè bản ghi cũ hơn. Nếu cùng phiên bản, cờ `is_tombstone = True` được ưu tiên để tránh mất lệnh xóa.
- Nhờ cơ chế lan truyền dịch tễ (*epidemic dissemination*), toàn bộ cụm hội tụ trong thời gian $O(\log N)$ vòng gossip.

---

## 4. Xử lý xóa phân tán bằng Death Certificates (Tombstones)

Nếu một bản sao xóa trực tiếp `del store[key]` khỏi bộ nhớ, ở vòng gossip kế tiếp một bản sao cũ chưa nhận lệnh xóa sẽ đẩy lại bản ghi cũ (`Ver 1`), gây ra **Nghịch lý hồi sinh dữ liệu (Recreation Paradox)**.

- **Giải pháp Tombstone:** Thao tác `DELETE key='user1'` ghi một bản ghi đặc biệt với `value = None`, `is_tombstone = True`, và `version = max_version + 1` (Ver 2) lên $N_W$ bản sao.
- **Lan truyền & Hội tụ:** Anti-Entropy lan truyền Tombstone (Ver 2 > Ver 1) tới toàn bộ $S_1..S_5$. Khi Client đọc gặp bản ghi có phiên bản cao nhất là Tombstone, hệ thống trả về `NOT FOUND (Deleted)`.
- **Thu gom rác (Garbage Collection):** Sau khoảng thời gian $T_{\text{cleanup}}$ đủ dài để bảo đảm mọi nút đã hội tụ, các Tombstone hết hạn mới được dọn sạch khỏi RAM.

---

## 5. Đánh giá theo Rubric (Lecture 08 Slide 38)

- **Gifford Quorum Voting Implementation (35%):** Hỗ trợ cấu hình $N_R, N_W$, kiểm tra quy tắc giao nhau và chọn phiên bản cao nhất khi đọc.
- **Anti-Entropy Sync Logic (30%):** Đồng bộ Push-Pull 2 chiều định kỳ 2 giây trên kết nối TCP socket giữa 5 tiến trình.
- **Tombstone Handling (25%):** Xóa bằng Death Certificates để tránh hiện tượng hồi sinh bản ghi cũ khi gossip, có dọn rác theo ngưỡng $T_{\text{cleanup}}$.
- **Documentation (10%):** Báo cáo kiến trúc, trace log khớp Slide 38 và giao diện Web Dashboard trực quan.
