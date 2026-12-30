# BÁO CÁO THIẾT KẾ — LAB 07: CLIENT-CENTRIC SESSION PROXY SIMULATOR

- **Trường:** Khoa Công nghệ Thông tin 2, Học viện Công nghệ Bưu chính Viễn thông - Phân viện Thành phố Hồ Chí Minh
- **Môn học phần:** INT1405 Hệ thống Phân tán
- **Sinh viên thực hiện:** Võ Gia Huy — **MSSV:** `N23DCCN163` — **Email:** `n23dccn163@student.ptithcm.edu.vn`
- **Chương / Bài giảng:** Lecture 07 — Consistency Models (Slide 37–38)

---

## 1. Kiến trúc Session Proxy & 3 Bản sao dữ liệu

Hệ thống đặt một tầng trung gian `ClientSessionProxy` (`proxy.py`) đứng giữa ứng dụng khách di động và 3 máy chủ bản sao `S1, S2, S3` (`replica.py`). Mỗi bản sao lưu kho Key-Value, vector clock 3 chiều `[c1, c2, c3]` và nhật ký ghi `write_log`.

```mermaid
sequenceDiagram
    participant C as Mobile Client
    participant P as ClientSessionProxy (V_write, V_read)
    participant S1 as Replica S1
    participant S2 as Replica S2 (Stale)

    C->>P: Write W1 (Profile Name = 'Alice')
    P->>S1: apply_write(W1)
    S1-->>P: ACK, Clock = (1,0,0)
    Note over P: Update V_write = (1,0,0)

    C->>P: Read R1 routed to S2
    Note over P: Check S2 Clock (0,0,0) < V_write (1,0,0) -> FAIL
    P->>S1: Fetch missing Write-Set [W1]
    P->>S2: sync_write_set([W1]) -> S2 Clock = (1,0,0)
    S2-->>C: Return 'Alice' (RYW Preserved)
```

## 2. Cơ chế theo dõi Vector phiên & Bảo toàn 2 cam kết

Với mỗi `client_id`, Proxy duy trì hai vector phiên:
- **$V_{\text{write}}$:** Ghi nhận mọi thao tác ghi mà chính client đã thực hiện.
- **$V_{\text{read}}$:** Ghi nhận trạng thái mới nhất mà client từng nhìn thấy qua các thao tác đọc trước đó.

Trước khi cho phép đọc tại bản sao $S_k$ có đồng hồ $C(S_k)$:
1. **Read-Your-Writes (RYW):** Kiểm tra $C(S_k) \ge V_{\text{write}}$ (theo từng thành phần). Nếu vi phạm, client có nguy cơ không thấy bản ghi vừa tự viết khi chuyển sang máy chủ khác.
2. **Monotonic Reads (MR):** Kiểm tra $C(S_k) \ge V_{\text{read}}$. Nếu vi phạm, client có nguy cơ thấy dữ liệu bị quay ngược về phiên bản cũ hơn lần đọc trước.

## 3. Phục hồi bản sao cũ (Stale Replica Recovery)

Khi phát hiện bản sao đích bị chậm ($C(S_k) < \max(V_{\text{write}}, V_{\text{read}})$), Proxy tìm một bản sao nguồn thỏa mãn vector yêu cầu, kéo tập bản ghi còn thiếu (`write_log`) về đồng bộ cho $S_k$ trước khi thực thi lệnh đọc. Nhờ đó, cả hai kịch bản kiểm thử trong `main.py` (Test 1: RYW khi chuyển `S1 -> S2`; Test 2: Monotonic Reads khi chuyển `S1 -> S3`) đều đảm bảo tính nhất quán theo góc nhìn client.
