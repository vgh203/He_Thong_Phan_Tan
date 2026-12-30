# Bài tập 11 — RESTful Order Management & OpenAPI 3.0 Simulator

## (A) Thông tin chung

| Hạng mục | Thông tin chi tiết |
| :--- | :--- |
| **Trường / Khoa** | Khoa Công nghệ Thông tin 2, Học viện Công nghệ Bưu chính Viễn thông - Phân viện Thành phố Hồ Chí Minh |
| **Môn học phần** | INT1405 Hệ thống Phân tán |
| **Mã sinh viên** | `N23DCCN163` |
| **Họ và tên** | Võ Gia Huy |
| **Email trường cung cấp** | `n23dccn163@student.ptithcm.edu.vn` *(tài khoản GitHub tạo repo: `vgh203`)* |
| **Nhóm bài tập** | Group 2 — Midterm Exam Labs (Bài tập cuối Lecture 11) |

---

## (B) Mô tả bài tập, Hướng dẫn cài đặt & Minh chứng thực thi

### 1. Thông tin mô tả bài tập (Chương 11 — Lecture 11: Distributed Web Services & SOA Architecture)

- **Tên bài tập:** RESTful Order Management & OpenAPI Simulator.
- **Mục tiêu & Yêu cầu kỹ thuật như đã giao (Group 2 — Midterm Exam Labs):**
  1. **Thiết kế tài nguyên RESTful & Ngữ nghĩa HTTP (Richardson Level 2+ / Level 3):** Xây dựng dịch vụ REST trên `/api/v1/orders` ánh xạ đầy đủ các phương thức `GET`, `POST`, `PUT`, `DELETE` kèm mã trạng thái chuẩn `2xx` (`200 OK`, `201 Created` + header `Location`, `204 No Content`) và `4xx` (`400 Bad Request`, `401 Unauthorized`, `403 Forbidden`, `404 Not Found`, `409 Conflict`).
  2. **Siêu liên kết HATEOAS (`_links`) & Máy trạng thái đơn hàng:** Nhúng động khối `_links` vào từng phản hồi JSON chỉ dẫn các thao tác chuyển trạng thái hợp lệ (`Pay`, `Cancel`, `Ship`, `Update`, `Delete`) theo vòng đời `CREATED -> PAID -> SHIPPED` / `CANCELLED`, từ chối mọi chuyển trạng thái không hợp lệ bằng mã `409 Conflict`.
  3. **Xác thực JWT & Phân quyền (JWT Auth & RBAC):** Cấp phát và xác thực **JWT Bearer Token (HS256)** qua `POST /api/v1/auth/token`, từ chối truy cập thiếu token / token hết hạn / chữ ký giả mạo (`401 Unauthorized`) và kiểm soát vai trò `admin` / `customer` (`403 Forbidden`).
  4. **Đặc tả OpenAPI 3.0 YAML:** Cung cấp tệp đặc tả đầy đủ chuẩn **OpenAPI 3.0.3** ([`openapi.yaml`](./openapi.yaml)), phục vụ tại `/openapi.yaml` cùng giao diện tương tác Swagger UI tại `/docs`.
- **Sản phẩm bàn giao (Key Deliverables):**
  - Mã nguồn dịch vụ RESTful bằng Python/Flask ([`app.py`](./app.py), [`models.py`](./models.py), [`auth.py`](./auth.py), [`main.py`](./main.py), [`test_lab11.py`](./test_lab11.py)).
  - Tệp đặc tả chuẩn **OpenAPI 3.0.3 YAML** ([`openapi.yaml`](./openapi.yaml)).
  - Nhật ký thực thi HTTP đầu-cuối ([`sample_http_trace.log`](./sample_http_trace.log)) & Báo cáo thiết kế ([`REPORT.md`](./REPORT.md)).
- **Thang điểm đánh giá (Grading Rubric — 10 điểm):**
  - RESTful Resource Design & HTTP Verb Semantics: **35%**
  - HATEOAS Hypermedia Links & State Transitions: **25%**
  - JWT Authentication & Security + OpenAPI 3.0 YAML & HTTP Execution Trace Log: **40%**

---

### 2. Cấu trúc thư mục dự án

```text
.
├── app.py                               # Ứng dụng Flask REST API (/api/v1/orders, /openapi.yaml, /docs, /)
├── models.py                            # Mô hình Order, bộ kiểm tra hợp lệ, máy trạng thái & HATEOAS _links
├── auth.py                              # Cấp phát & xác thực JWT Bearer (HS256) và decorator phân quyền RBAC
├── openapi.yaml                         # Tệp đặc tả hợp đồng API đầy đủ chuẩn OpenAPI 3.0.3 YAML
├── main.py                              # Trình mô phỏng tự động thực thi 16 kịch bản HTTP đầu-cuối
├── test_lab11.py                        # Bộ kiểm thử tự động pytest (7 test cases)
├── templates/
│   └── index.html                       # Giao diện Web Dashboard tương tác RESTful + HATEOAS + Trace Log
├── sample_http_trace.log                # Nhật ký mẫu 16 yêu cầu HTTP thực tế (dữ liệu minh chứng)
├── REPORT.md                            # Báo cáo thiết kế kiến trúc RESTful Level 3, HATEOAS, JWT & OpenAPI
├── requirements.txt                     # Danh sách thư viện cần cài đặt
├── screenshots/
│   ├── lab11_http_trace_part1.png       # Ảnh chụp màn hình OpenAPI 3.0, JWT Auth, REST CRUD & HATEOAS
│   ├── lab11_http_trace.png             # Ảnh chụp màn hình chuyển trạng thái, DELETE 204, 404 & PASSED
│   └── lab11_pytest_results.png         # Ảnh chụp màn hình kết quả kiểm thử pytest (7/7 PASSED)
└── README.md                            # Tài liệu hướng dẫn và thông tin nộp bài
```

---

### 3. Hướng dẫn cài đặt và chạy chương trình

#### Yêu cầu môi trường
- **Python 3.8+**
- Thư viện: `Flask`, `PyJWT`, `requests`, `pytest` (khai báo trong [`requirements.txt`](./requirements.txt)).

#### Các bước cài đặt & thực thi
1. Clone repository và cài đặt thư viện:
   ```bash
   git clone https://github.com/vgh203/INT1405-Lab11-RESTful-Order-OpenAPI.git
   cd INT1405-Lab11-RESTful-Order-OpenAPI
   pip install -r requirements.txt
   ```
2. **Cách 1 — Chạy kịch bản kiểm thử HTTP đầu-cuối (xuất HTTP Execution Trace Log):**
   ```bash
   python main.py
   ```
   Tự động khởi chạy server trên `http://127.0.0.1:5011` và chạy lần lượt 16 kịch bản HTTP thực tế kiểm chứng `200/201/204`, `400/401/403/404/409`, HATEOAS `_links`, JWT Auth và OpenAPI 3.0 YAML.
3. **Cách 2 — Chạy bộ kiểm thử tự động (Pytest):**
   ```bash
   python -m pytest -v test_lab11.py
   ```
4. **Cách 3 — Khởi chạy Server để trải nghiệm Web Dashboard & Swagger UI:**
   ```bash
   python app.py
   ```
   Sau đó mở trình duyệt tại:
   - Web Dashboard tương tác: `http://127.0.0.1:5011/`
   - Đặc tả OpenAPI 3.0 YAML: `http://127.0.0.1:5011/openapi.yaml`
   - Tài liệu tương tác Swagger UI: `http://127.0.0.1:5011/docs`
   - Tài khoản demo cấp JWT: `admin / admin123` (toàn quyền) hoặc `customer / user123` (kiểm thử RBAC `403 Forbidden`).

---

### 4. Ảnh chụp màn hình minh chứng chương trình đã chạy

#### 4.1. Nhật ký thực thi HTTP đầu-cuối — Phần 1 (OpenAPI 3.0, JWT Auth, REST CRUD & HATEOAS)
![Lab 11 HTTP Trace Part 1](./screenshots/lab11_http_trace_part1.png)

#### 4.2. Nhật ký thực thi HTTP đầu-cuối — Phần 2 (State Transitions, RBAC, DELETE 204 & 404)
![Lab 11 HTTP Execution Trace](./screenshots/lab11_http_trace.png)

#### 4.3. Kết quả bộ kiểm thử tự động Pytest (7/7 PASSED)
![Lab 11 Pytest Results](./screenshots/lab11_pytest_results.png)

> Xem thêm báo cáo thiết kế kiến trúc chi tiết tại [`REPORT.md`](./REPORT.md) và đặc tả API tại [`openapi.yaml`](./openapi.yaml).
