# BÁO CÁO THIẾT KẾ KIẾN TRÚC — LAB 04: DISTRIBUTED LEADER ELECTION SIMULATOR (BULLY ALGORITHM)

- **Trường:** Khoa Công nghệ Thông tin 2, Học viện Công nghệ Bưu chính Viễn thông - Phân viện Thành phố Hồ Chí Minh
- **Môn học phần:** INT1405 Hệ thống Phân tán
- **Sinh viên thực hiện:** Võ Gia Huy — **MSSV:** `N23DCCN163` — **Email:** `n23dccn163@student.ptithcm.edu.vn`
- **Chương / Bài giảng:** Lecture 04 — Processes and Coordination (Slide 36–37)

---

## 1. Tổng quan kiến trúc hệ thống

Hệ thống mô phỏng cụm phân tán gồm **5 tiến trình độc lập** ($P_1, P_2, P_3, P_4, P_5$) giao tiếp trực tiếp qua **TCP Sockets** trên `localhost` (cổng `5001` đến `5005`). Mỗi tiến trình (`BullyNode`) duy trì một máy trạng thái phân tán với 4 luồng/tác vụ đồng thời:

1. **TCP Server Listener Thread (`_listen_loop`):** Lắng nghe kết nối đến trên cổng $5000 + \text{id}$ và phân phối mỗi kết nối cho một luồng xử lý riêng (`_handle_client`) để tránh nghẽn I/O.
2. **Heartbeat Monitor Thread (`_heartbeat_loop`):** Các node follower định kỳ mỗi **0.5 giây** gửi bản tin `HEARTBEAT` tới `leader_id` hiện tại.
3. **Bully Election Engine (`start_election`):** Thực thi nghi thức bầu chọn theo thứ tự ưu tiên định danh ($P_5 > P_4 > P_3 > P_2 > P_1$).
4. **Transport Layer (`transport.py`):** Đóng gói bản tin định dạng JSON kết thúc bằng `\n` (newline-delimited framing) kèm cơ chế timeout socket an toàn (`timeout=1.0s`).

```mermaid
flowchart TB
    subgraph Cluster["Distributed 5-Node TCP Cluster (127.0.0.1)"]
        P1["P1 (:5001) - Follower"]
        P2["P2 (:5002) - Follower"]
        P3["P3 (:5003) - Follower"]
        P4["P4 (:5004) - Next Highest"]
        P5["P5 (:5005) - Initial Leader (Crash Target)"]
    end
    P1 -- "HEARTBEAT (0.5s)" --> P5
    P2 -- "HEARTBEAT (0.5s)" --> P5
    P3 -- "HEARTBEAT (0.5s)" --> P5
    P4 -- "HEARTBEAT (0.5s)" --> P5
```

---

## 2. Cơ chế phát hiện lỗi tự động (Heartbeat Failure Detection)

Trong môi trường mạng không đồng bộ, một node chỉ có thể nghi ngờ Leader đã gặp sự cố thông qua cơ chế hết thời gian chờ (Timeout):

- **Chu kỳ thăm dò ($T_{hb}$):** `0.5s`.
- **Ngưỡng phát hiện lỗi:** Sau **3 lần ping liên tiếp thất bại** ($\approx 1.5\text{s}$) không nhận được `HEARTBEAT_ACK` (hoặc socket bị từ chối kết nối sau khi $P_5$ đóng server socket khi `crash()`), node nghi ngờ Leader $P_5$ đã chết.
- **Chống khởi tạo trùng lặp:** Cờ trạng thái `state == 'ELECTION'` được bảo vệ bởi `threading.Lock()` giúp mỗi node chỉ tham gia một phiên bầu chọn tại một thời điểm, tránh bão thông điệp thừa.

---

## 3. Máy trạng thái & Luồng bản tin thuật toán Bully

Khi một node $P_i$ (ví dụ $P_2$) phát hiện $P_5$ hết thời gian chờ:

```mermaid
sequenceDiagram
    participant P1
    participant P2
    participant P3
    participant P4
    participant P5 as P5 (CRASHED)

    Note over P5: [SYSTEM] Active Leader P5 terminated.
    P2--xP5: HEARTBEAT (3x Timeout)
    Note over P2: [P2] Timeout detected! Initiating Election...
    P2->>P3: ELECTION
    P2->>P4: ELECTION
    P2--xP5: ELECTION (No response)
    P3-->>P2: OK
    P4-->>P2: OK
    P4--xP5: ELECTION (Timeout)
    Note over P4: [P4] Timeout waiting for P5 -> NEW LEADER!
    P4->>P1: COORDINATOR (leader=4)
    P4->>P2: COORDINATOR (leader=4)
    P4->>P3: COORDINATOR (leader=4)
```

### Đặc tả chuyển trạng thái của `BullyNode`
| Trạng thái | Ý nghĩa | Điều kiện chuyển trạng thái |
| :--- | :--- | :--- |
| `NORMAL` | Hoạt động bình thường (Follower) | Nhận `COORDINATOR` từ node cao hơn |
| `ELECTION` | Đang tiến hành bầu cử | Timeout Heartbeat hoặc nhận `ELECTION` từ node thấp hơn |
| `LEADER` | Đang giữ vai trò điều phối cụm | Không nhận được bất kỳ `OK` nào sau timeout chờ các node $j > i$ |
| `DEAD` | Mô phỏng sự cố ngừng hoạt động | Gọi phương thức `crash()`, đóng server socket |

---

## 4. Phân tích độ phức tạp & Đánh đổi thiết kế

- **Độ phức tạp thông điệp (Message Complexity):**
  - Trường hợp tốt nhất ($P_4$ là node phát hiện lỗi đầu tiên): $O(N)$ bản tin (chỉ gửi 1 `ELECTION` tới $P_5$, timeout rồi phát $N-2$ bản tin `COORDINATOR`).
  - Trường hợp xấu nhất ($P_1$ phát hiện lỗi đầu tiên): $O(N^2)$ bản tin do hiệu ứng dây chuyền bầu chọn qua $P_2, P_3, P_4$.
- **So sánh với Ring Election:** Thuật toán Bully đạt **độ trễ hội tụ thấp hơn** (các node gửi song song tới nhóm ID cao hơn) nhưng đánh đổi bằng chi phí bản tin $O(N^2)$ thay vì $2N$ của Ring.
- **Giả định an toàn:** Mô hình áp dụng cho lỗi **Crash-Stop** (không xét lỗi Byzantine) và giả định mạng không phân vùng kéo dài (*Split-Brain*).

---

## 5. Kết quả kiểm chứng & Đánh giá theo Rubric

- **Election Protocol Logic (40%):** Triển khai chính xác máy trạng thái `ELECTION`, `OK`, `COORDINATOR` của Bully Algorithm.
- **Automated Failure Detection (30%):** Phát hiện chính xác sự cố ngừng hoạt động của $P_5$ qua Heartbeat và tự động hội tụ toàn bộ cụm ($P_1..P_4$) về Leader mới $P_4$.
- **Execution Trace Output (20%):** Nhật ký thực thi in rõ trình tự từng bản tin theo đúng định dạng Lecture 04 Slide 37.
- **Design Report (10%):** Báo cáo đầy đủ sơ đồ kiến trúc, máy trạng thái và phân tích đánh đổi.
