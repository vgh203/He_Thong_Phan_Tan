# BÁO CÁO BẢO MẬT & KIẾN TRÚC — LAB 09: SECURE RPC & KDC AUTHENTICATION PROXY SIMULATOR

- **Trường:** Khoa Công nghệ Thông tin 2, Học viện Công nghệ Bưu chính Viễn thông - Phân viện Thành phố Hồ Chí Minh
- **Môn học phần:** INT1405 Hệ thống Phân tán
- **Sinh viên thực hiện:** Võ Gia Huy — **MSSV:** `N23DCCN163` — **Email:** `n23dccn163@student.ptithcm.edu.vn`
- **Chương / Bài giảng:** Lecture 09 — Security Concepts (Slide 39–40)

---

## 1. Mô hình đe dọa & Mục tiêu bảo mật (Threat Model)

Trong kiến trúc phân tán Client–Server truyền thống, lời gọi thủ tục từ xa (RPC) truyền qua mạng không tin cậy dễ bị tấn công bởi kẻ thù Dolev–Yao (nghe lén, sửa đổi gói tin trên đường truyền, phát lại gói tin cũ, giả mạo danh tính). Hệ thống thiết kế **3 tiến trình Socket TCP độc lập** (`KDC Daemon :9001`, `Server_Bob :9002`, `Client Alice`) nhằm bảo đảm 4 thuộc tính an toàn:

1. **Xác thực hai chiều (Mutual Authentication):** Thông qua Trung tâm phân phối khóa (KDC) dùng giao thức **Needham-Schroeder**.
2. **Bảo mật nội dung (Confidentiality):** Mã hóa toàn bộ payload RPC bằng **AES-256-CBC** với khóa phiên $K_{AB}$ và IV ngẫu nhiên 128-bit cho mỗi bản tin.
3. **Toàn vẹn & Xác thực thông điệp (Integrity):** Mô hình **Encrypt-then-MAC** sử dụng **HMAC-SHA256** và so sánh hằng thời gian (`hmac.compare_digest`) chống *Timing Attack*.
4. **Chống tấn công phát lại (Anti-Replay Protection):** Mỗi gói RPC chứa một mã `nonce_rpc` duy nhất; máy chủ lưu vết `seen_nonces` và chặn lập tức mọi gói tin trùng Nonce.

---

## 2. Giao thức bắt tay Needham-Schroeder & Kênh RPC bảo mật

```mermaid
sequenceDiagram
    autonumber
    participant A as Client (Alice)
    participant KDC as KDC Daemon (:9001)
    participant B as Server_Bob (:9002)

    A->>KDC: {Alice, Server_Bob, R_A = 84920}
    Note over KDC: Generate 256-bit K_AB<br/>Ticket_Bob = E_KB(K_AB, Alice)
    KDC->>A: E_KA(R_A, Server_Bob, K_AB, Ticket_Bob)
    Note over A: Decrypt with K_A, verify R_A
    A->>B: Ticket_Bob
    Note over B: Decrypt Ticket_Bob with K_B -> K_AB
    B->>A: E_KAB(R_B = 10492)
    A->>B: E_KAB(R_B - 1 = 10491)
    Note over A,B: Mutual Authentication Complete!
    A->>B: IV || E_KAB(nonce_rpc, Write('Balance', 500)) || HMAC_SHA256
    Note over B: Verify HMAC -> Decrypt AES-CBC -> Check Nonce -> Execute RPC
    B-->>A: Encrypted & Authenticated RPC Response
```

---

## 3. Phân tích các kịch bản tấn công & Phòng thủ đã kiểm chứng

Hệ thống đã được kiểm thử cả bằng mô phỏng end-to-end (`main.py` / `run_simulation.py`) lẫn bộ kiểm thử tự động `pytest` (`test_secure_rpc.py` — 6/6 test cases PASS):

| Kịch bản tấn công | Cơ chế phòng thủ | Kết quả thực nghiệm |
| :--- | :--- | :--- |
| **Replay Attack** (kẻ tấn công gửi lại nguyên văn gói tin `Write('Balance', 500)` hợp lệ đã bắt được trước đó) | Server kiểm tra `nonce_rpc` trong tập `seen_nonces` | Server phát hiện `[REPLAY ATTACK DETECTED]`, trả mã lỗi `REPLAY_ATTACK_DETECTED` và không thay đổi trạng thái `Balance`. |
| **MITM Ciphertext Tampering** (kẻ tấn công lật 1 bit trong bản mã AES-CBC trên đường truyền) | Server tính lại $\text{HMAC-SHA256}(K_{AB}, \text{IV} \parallel \text{CT})$ trước khi giải mã | Server phát hiện `[INTEGRITY VIOLATION]`, hủy gói tin ngay ở tầng MAC (`HMAC_VERIFICATION_FAILED`), ngăn chặn tấn công Padding Oracle. |
| **Impersonation / Invalid Challenge** (giả mạo Client phản hồi sai $R_B - 1$) | Server đối chiếu `resp_nonce == R_B - 1` | Từ chối thiết lập kênh phiên. |

---

## 4. Đánh giá theo Rubric (Lecture 09 Slide 40)

- **KDC Handshake & Ticket Generation (35%):** Cấp vé và khóa phiên 256-bit chuẩn Needham-Schroeder.
- **AES Encryption & HMAC Channel Security (30%):** AES-256-CBC (PKCS#7, IV ngẫu nhiên) kết hợp Encrypt-then-MAC HMAC-SHA256.
- **Nonce Replay Mitigation (25%):** Lưu vết các Nonce đã xử lý để phát hiện và từ chối gói tin phát lại.
- **Documentation & Code Structure (10%):** Chia module rõ ràng theo chức năng, kèm bộ kiểm thử `pytest`, giao diện quan sát và log theo mẫu Slide 40.
