# BÁO CÁO THIẾT KẾ KIẾN TRÚC — LAB 05: TWO-PHASE COMMIT (2PC) SIMULATOR WITH WAL & RECOVERY

- **Trường:** Khoa Công nghệ Thông tin 2, Học viện Công nghệ Bưu chính Viễn thông - Phân viện Thành phố Hồ Chí Minh
- **Môn học phần:** INT1405 Hệ thống Phân tán
- **Sinh viên thực hiện:** Võ Gia Huy — **MSSV:** `N23DCCN163` — **Email:** `n23dccn163@student.ptithcm.edu.vn`
- **Chương / Bài giảng:** Lecture 05 — Transactions and Fault Tolerance (Slide 53–54)

---

## 1. Kiến trúc hệ thống & Giao thức Two-Phase Commit (2PC)

Hệ thống mô phỏng giao dịch phân tán nguyên tử gồm **1 Coordinator** (TCP cổng `6000`) và **3 Participant độc lập** ($P_1, P_2, P_3$ trên cổng `6001, 6002, 6003`). Mọi nút đều ghi nhật ký xuống bộ nhớ bền vững (**Write-Ahead Logging — WAL**) trước khi truyền thông điệp mạng.

```mermaid
sequenceDiagram
    participant C as Coordinator (:6000)
    participant P1 as P1 (:6001)
    participant P2 as P2 (:6002)
    participant P3 as P3 (:6003)

    Note over C: WAL fsync(START_2PC)
    C->>P1: VOTE_REQUEST (Tx)
    C->>P2: VOTE_REQUEST (Tx)
    C->>P3: VOTE_REQUEST (Tx)

    Note over P1,P2: WAL fsync(PREPARED)
    P1-->>C: VOTE_COMMIT
    P2-->>C: VOTE_COMMIT
    Note over P3: Lock Conflict! WAL fsync(ABORTED)
    P3-->>C: VOTE_ABORT

    Note over C: WAL fsync(GLOBAL_ABORT)
    C->>P1: GLOBAL_ABORT
    C->>P2: GLOBAL_ABORT
    C->>P3: GLOBAL_ABORT
    P1-->>C: ACK (Rollback Complete)
    P2-->>C: ACK (Rollback Complete)
    P3-->>C: ACK (Rollback Complete)
```

---

## 2. Lưu trữ bền vững (Stable Storage & `os.fsync`)

Lớp `WriteAheadLog` (`wal.py`) cài đặt quy tắc **Write-Ahead Logging** nghiêm ngặt:
- Mỗi tiến trình có tệp log JSON-Lines riêng: `wal_coordinator.log`, `wal_p1.log`, `wal_p2.log`, `wal_p3.log`.
- Mỗi lần gọi `append(tx_id, state, data)` được bảo vệ bởi `threading.Lock()`, ghi chuỗi JSON xuống buffer và lập tức gọi **`f.flush()` + `os.fsync(f.fileno())`** để ép hệ điều hành đồng bộ dữ liệu xuống đĩa vật lý trước khi gửi gói tin TCP.
- Nhờ đó, nếu tiến trình bị dừng đột ngột ngay sau khi bỏ phiếu `VOTE_COMMIT`, trạng thái `PREPARED` cùng bản sao dữ liệu giao dịch vẫn được bảo toàn nguyên vẹn.

---

## 3. Giao thức chịu lỗi & Phục hồi sau sự cố (Crash-Recovery Protocol)

Trong **Kịch bản 3 (Tx 103)**, hệ thống bơm lỗi (*fault injection*) để $P_2$ bị sập (`fail_on_prepared = True`) ngay sau khi đã ghi `PREPARED` vào WAL và gửi `VOTE_COMMIT` cho Coordinator:

1. Coordinator nhận đủ 3 phiếu đồng thuận, ghi bền vững `GLOBAL_COMMIT` vào `wal_coordinator.log` và phát lệnh Commit.
2. $P_1, P_3$ áp dụng dữ liệu thành công; $P_2$ đang chết nên không nhận được gói tin.
3. Khi $P_2$ khởi động lại (*Reboot*), hàm `recover()` đọc toàn bộ `wal_p2.log`:
   - Tái dựng các giao dịch đã `COMMITTED` vào `data_store`.
   - Phát hiện **Tx 103** dừng lại ở trạng thái **`PREPARED` (In-Doubt)**.
   - Gửi yêu cầu **`DECISION_QUERY`** tới Coordinator (`127.0.0.1:6000`).
4. Coordinator tra cứu `wal_coordinator.log`, phản hồi `GLOBAL_COMMIT`.
5. $P_2$ ghi `COMMITTED` vào WAL và cập nhật dữ liệu `{'account': 'Charlie', 'balance': 1200}` vào `data_store`, giữ tính nguyên tử (Atomicity) giữa các nút.

### Phân tích hạn chế Blocking của 2PC
Nếu Coordinator sập ở trạng thái `WAIT` sau khi tất cả Participant đã `PREPARED` và chưa có quyết định nào được phát ra, các Participant phải chờ Coordinator phục hồi (tính chất *blocking* của 2PC, vốn chỉ có thể khắc phục bằng 3PC hoặc Paxos/Raft Commit).

---

## 4. Đánh giá theo Rubric (Lecture 05 Slide 54)

- **2PC Protocol & State Machines (40%):** Đầy đủ Pha 1 (Vote) và Pha 2 (Global Decision) cho cả Commit và Abort.
- **Stable Storage WAL (30%):** Ghi nối đồng bộ kèm `flush` + `os.fsync` trước khi phát bản tin mạng.
- **Failure Injection & Log Recovery Test (20%):** Kiểm chứng tự động 3 kịch bản (Normal Commit Tx 101, Lock Conflict Abort Tx 102, Participant Crash & WAL Reboot Recovery Tx 103).
- **Design Report & Documentation (10%):** Đầy đủ báo cáo, sơ đồ và tập tin WAL log mẫu trong thư mục `sample_wal_logs/`.
