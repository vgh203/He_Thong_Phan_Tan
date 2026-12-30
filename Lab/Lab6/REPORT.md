# BÁO CÁO THỰC HÀNH — LAB 06: QUORUM-BASED KEY-VALUE STORE (GIFFORD VOTING RULES)

- **Trường:** Khoa Công nghệ Thông tin 2, Học viện Công nghệ Bưu chính Viễn thông - Phân viện Thành phố Hồ Chí Minh
- **Môn học phần:** INT1405 Hệ thống Phân tán
- **Sinh viên thực hiện:** Võ Gia Huy — **MSSV:** `N23DCCN163` — **Email:** `n23dccn163@student.ptithcm.edu.vn`
- **Chương / Bài giảng:** Lecture 06 — Consistency and Replication (Slide 37–38)

---

## 1. Quy tắc bỏ phiếu đại biểu Gifford (1979)

Với cụm gồm $N$ bản sao có trọng số ngang nhau (mỗi bản sao 1 phiếu), tập ngưỡng đọc $N_R$ và ngưỡng ghi $N_W$ phải đồng thời thỏa hai bất đẳng thức:

1. **Rule 1 — Giao nhau Đọc–Ghi (Read–Write Overlap):**
   $$N_R + N_W > N$$
   Đảm bảo bất kỳ nhóm đọc nào kích thước $N_R$ cũng giao ít nhất 1 nút với nhóm ghi gần nhất kích thước $N_W$. Khi đọc, client lấy bản ghi có số phiên bản (`version`) cao nhất nên tránh được lỗi đọc dữ liệu cũ (*Stale Read*).
2. **Rule 2 — Giao nhau Ghi–Ghi (Write–Write Overlap):**
   $$N_W > \frac{N}{2}$$
   Đảm bảo hai phép ghi đồng thời luôn có bản sao chung để tuần tự hóa số phiên bản, tránh xung đột *split-brain*.

## 2. Đánh giá các cấu hình kiểm thử với $N = 5$ bản sao

| Cấu hình | $N_R$ | $N_W$ | $N_R + N_W > 5$ | $N_W > 2.5$ | Chịu lỗi Đọc / Ghi | Trạng thái |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Read-Heavy (Fast Reads)** | 1 | 5 | 6 > 5 (Đạt) | 5 > 2.5 (Đạt) | 4 / 0 nút | Hợp lệ |
| **Balanced Majority** | 3 | 3 | 6 > 5 (Đạt) | 3 > 2.5 (Đạt) | 2 / 2 nút | Hợp lệ |
| **Write-Conservative** | 4 | 3 | 7 > 5 (Đạt) | 3 > 2.5 (Đạt) | 1 / 2 nút | Hợp lệ |
| **Invalid (No R/W Overlap)** | 2 | 2 | 4 <= 5 (Lỗi) | 2 <= 2.5 (Lỗi) | Không an toàn | Bị từ chối |
| **Invalid (No W/W Overlap)** | 4 | 2 | 6 > 5 (Đạt) | 2 <= 2.5 (Lỗi) | Không an toàn | Bị từ chối |

## 3. Phân tích kịch bản sự cố & Nguy cơ khi vi phạm Quorum

- **Chịu lỗi trên Balanced Majority ($N=5, N_R=3, N_W=3$):** Khi 2 nút (`R4, R5`) gặp sự cố, 3 nút còn lại vẫn đáp ứng đủ ngưỡng cho cả đọc và ghi. Khi nút thứ 3 (`R3`) tiếp tục sập, hệ thống từ chối thao tác để bảo toàn tính nhất quán thay vì chấp nhận ghi lệch.
- **Minh họa Stale Read trên cấu hình không hợp lệ ($N_R=2, N_W=2$):** Ghi `price:item1 = 250 (Ver 1)` lên `R1, R2` rồi đọc trên `R4, R5` trả về `None (Ver 0)` do tập đọc và tập ghi hoàn toàn rời nhau.
