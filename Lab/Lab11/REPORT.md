# BÁO CÁO THIẾT KẾ KIẾN TRÚC — LAB 11: RESTful ORDER MANAGEMENT & OPENAPI 3.0 SIMULATOR

- **Trường:** Khoa Công nghệ Thông tin 2, Học viện Công nghệ Bưu chính Viễn thông - Phân viện Thành phố Hồ Chí Minh
- **Môn học phần:** INT1405 Hệ thống Phân tán
- **Sinh viên thực hiện:** Võ Gia Huy — **MSSV:** `N23DCCN163` — **Email:** `n23dccn163@student.ptithcm.edu.vn`
- **Chương / Bài giảng:** Lecture 11 — Distributed Web Services & SOA Architecture (Group 2 Midterm Exam Labs)

---

## 1. Kiến trúc RESTful & Mô hình trưởng thành Richardson (Level 3)

Dịch vụ quản lý đơn hàng (`/api/v1/orders`) được thiết kế đạt **Richardson Maturity Model Level 3** (vượt chuẩn Level 2+ yêu cầu):

- **Level 1 — Resources:** Mọi thực thể được định danh rõ bằng danh từ số nhiều dạng phân cấp: `/api/v1/orders`, `/api/v1/orders/{order_id}`.
- **Level 2 — HTTP Verbs & Status Semantics:** Ánh xạ chính xác phương thức HTTP (`GET`, `POST`, `PUT`, `DELETE`) và tập mã trạng thái phản hồi chuẩn RFC 9110:
  - `200 OK`, `201 Created` (kèm header `Location`), `204 No Content`.
  - `400 Bad Request` (dữ liệu không hợp lệ), `401 Unauthorized` (thiếu/sai/hết hạn JWT), `403 Forbidden` (sai vai trò RBAC), `404 Not Found` (không tìm thấy tài nguyên), `409 Conflict` (vi phạm quy tắc chuyển trạng thái).
- **Level 3 — HATEOAS Hypermedia Controls (`_links`):** Mỗi phản hồi JSON tự động nhúng danh sách siêu liên kết `_links` hợp lệ theo trạng thái hiện thời của đơn hàng, giúp client điều hướng động mà không cần hard-code quy tắc nghiệp vụ.

---

## 2. Máy trạng thái đơn hàng & Bản đồ liên kết HATEOAS (`_links`)

```mermaid
stateDiagram-v2
    [*] --> CREATED : POST /api/v1/orders (201)
    CREATED --> CREATED : PUT /api/v1/orders/{id} (200)
    CREATED --> PAID : POST /pay (200)
    CREATED --> CANCELLED : POST /cancel (200)
    CREATED --> [*] : DELETE (204, admin)
    PAID --> SHIPPED : POST /ship (200, admin)
    PAID --> CANCELLED : POST /cancel (200)
    CANCELLED --> [*] : DELETE (204, admin)
    SHIPPED --> [*] : Terminal State
```

| Trạng thái hiện tại | Các khóa `_links` được sinh động trong JSON | Hành động bị từ chối (`409 Conflict`) |
| :--- | :--- | :--- |
| `CREATED` | `self`, `collection`, `update`, `delete`, `pay`, `cancel` | `ship` (chưa thanh toán) |
| `PAID` | `self`, `collection`, `ship`, `cancel` | `update`, `delete`, `pay` (đã thanh toán) |
| `SHIPPED` | `self`, `collection` *(trạng thái kết thúc)* | `update`, `delete`, `pay`, `ship`, `cancel` |
| `CANCELLED` | `self`, `collection`, `delete` | `update`, `pay`, `ship`, `cancel` |

---

## 3. Xác thực phi trạng thái JWT & Kiểm soát truy cập (RBAC)

- **Endpoint cấp phát:** `POST /api/v1/auth/token` xác thực thông tin đăng nhập và ký phát **JSON Web Token (HS256)** chứa các trường `sub`, `role`, `iss`, `iat`, `exp`.
- **Phi trạng thái (Stateless):** Server không lưu session trong bộ nhớ, cho phép mở rộng ngang (*horizontal scaling*) dễ dàng trong hệ thống phân tán.
- **Phân quyền (RBAC):**
  - Vai trò `customer`: được tạo đơn (`POST`), xem (`GET`), thanh toán (`POST /pay`), hủy (`POST /cancel`). Nếu gọi `POST /ship` hoặc `DELETE` sẽ nhận **`403 Forbidden`**.
  - Vai trò `admin`: có toàn quyền thực thi nghiệp vụ vận chuyển (`ship`) và xóa dữ liệu (`DELETE`).

---

## 4. Đặc tả Contract-First với OpenAPI 3.0.3 YAML

Tệp [`openapi.yaml`](./openapi.yaml) định nghĩa hợp đồng API đầy đủ theo chuẩn **OpenAPI 3.0.3**:
- Khai báo `securitySchemes.BearerAuth` (`http` / `bearer` / `JWT`).
- Định nghĩa đầy đủ schema `OrderItem`, `OrderInput`, `OrderResponse`, `HypermediaLink`, `ErrorResponse`.
- Phục vụ trực tiếp tại `GET /openapi.yaml` và giao diện tương tác Swagger UI tại `GET /docs`, kèm bảng điều khiển trực quan tại `GET /`.

---

## 5. Đánh giá theo Rubric (Group 2 — Lecture 11)

- **RESTful Resource Design & HTTP Verb Semantics (35%):** Đầy đủ `GET`, `POST`, `PUT`, `DELETE` trên `/api/v1/orders` với mã trạng thái `200/201/204` và `400/401/403/404/409`.
- **HATEOAS Hypermedia Links & State Transitions (25%):** Sinh động `_links` cho `Pay`, `Cancel`, `Ship`, `Update`, `Delete` và chặn mọi chuyển trạng thái sai bằng `409 Conflict`.
- **JWT Auth & Security:** Đầy đủ cấp phát, kiểm tra chữ ký, kiểm tra hết hạn (`401`) và phân quyền RBAC (`403`).
- **OpenAPI 3.0 YAML & HTTP Execution Trace Log:** Tệp `openapi.yaml` chuẩn 3.0.3, 16 bước trace log thực thi qua HTTP thật (`main.py`), 7/7 test cases `pytest` đạt 100%.
