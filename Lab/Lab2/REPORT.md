# BÁO CÁO THỰC HÀNH — LAB 02: COMMUNICATION & NAMING LAB (TCP RPC STUB, CHORD DHT & DNS)

- **Trường:** Khoa Công nghệ Thông tin 2, Học viện Công nghệ Bưu chính Viễn thông - Phân viện Thành phố Hồ Chí Minh
- **Môn học phần:** INT1405 Hệ thống Phân tán
- **Sinh viên thực hiện:** Võ Gia Huy — **MSSV:** `N23DCCN163` — **Email:** `n23dccn163@student.ptithcm.edu.vn`
- **Chương / Bài giảng:** Lecture 02 — Distributed Communication and Naming

---

## 1. Mục tiêu bài thực hành

Bài thực hành khảo sát đồng thời hai cơ chế cốt lõi của truyền thông và định danh phân tán:
1. **Truyền thông RPC đóng gói (TCP JSON RPC Stub) & Định danh phẳng (Flat Naming — Chord DHT):** Tách định danh nút khỏi địa chỉ mạng (IP:Port) bằng bảng băm phân tán Chord sử dụng Finger Table $O(\log N)$.
2. **Định danh phân cấp (Structured/Hierarchical Naming — DNS):** Cấu hình vùng tên (Zone) và mô phỏng truy vấn phân giải lặp (*Iterative Resolution*) qua các bản ghi `NS`, `CNAME`, `A`.

## 2. Thiết kế TCP RPC Marshaling Stub & Vòng Chord DHT

- **Giao thức tầng truyền tải (`chord/network.py`):** Sử dụng TCP Socket với khung bản tin gồm 4 byte độ dài (`big-endian`) + chuỗi JSON UTF-8 (`send_rpc`), cho phép tuần tự hóa tham số yêu cầu (`STORE`, `LOOKUP`, `MESSAGE`, `FIND_SUCCESSOR`, `GET_INFO`) và giải tuần tự hóa kết quả trả về.
- **Định tuyến vòng Chord (`chord/node.py`, `chord/finger_table.py`):** Mỗi nút có ID băm trên vòng định danh $[0, 2^m - 1]$ và duy trì bảng Finger Table cùng các luồng nền `stabilize`, `fix_fingers`, `check_predecessor`.
- **Kiểm chứng di động địa chỉ (Location Transparency):** Khi nút `bob` thay đổi cổng từ `5202` sang `5204` và đăng ký lại vào DHT, nút `carol` vẫn tra cứu theo tên logic `node:bob` và gửi thông điệp RPC tới đúng địa chỉ mới.

## 3. Phân giải tên miền phân cấp DNS (Iterative Resolution)

```mermaid
sequenceDiagram
    participant R as Stub Resolver
    participant Root as Root Zone (.)
    participant TLD as TLD Server (ns1.vn-tld.net)
    participant Auth as Authoritative (ns1.ptithcm.edu.vn)

    R->>Root: Query portal.ptithcm.edu.vn (A)
    Root-->>R: Referral -> vn. IN NS ns1.vn-tld.net
    R->>TLD: Query portal.ptithcm.edu.vn (A)
    TLD-->>R: Referral -> ptithcm.edu.vn. IN NS ns1.ptithcm.edu.vn
    R->>Auth: Query portal.ptithcm.edu.vn (A)
    Auth-->>R: CNAME -> web-01.ptithcm.edu.vn
    Auth-->>R: Answer -> web-01.ptithcm.edu.vn IN A 14.225.254.101
```

## 4. Nhận xét

Định danh phân cấp (DNS) phù hợp với cấu trúc tên tổ chức có phân quyền quản trị rõ ràng và tận dụng caching theo tầng; trong khi định danh phẳng (Chord DHT) linh hoạt hơn trong môi trường ngang hàng (P2P) khi các nút thường xuyên thay đổi địa chỉ mạng.
