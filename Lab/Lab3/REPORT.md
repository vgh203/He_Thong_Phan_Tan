# BÁO CÁO THỰC HÀNH — LAB 03: LOGICAL CLOCK SIMULATOR (LAMPORT & VECTOR CLOCKS)

- **Trường:** Khoa Công nghệ Thông tin 2, Học viện Công nghệ Bưu chính Viễn thông - Phân viện Thành phố Hồ Chí Minh
- **Môn học phần:** INT1405 Hệ thống Phân tán
- **Sinh viên thực hiện:** Võ Gia Huy — **MSSV:** `N23DCCN163` — **Email:** `n23dccn163@student.ptithcm.edu.vn`
- **Chương / Bài giảng:** Lecture 03 — Time and Synchronization (Slide 53–54)

---

## 1. Kiến trúc mô phỏng 3 tiến trình song song

Hệ thống mô phỏng **3 luồng tiến trình độc lập** (`P0`, `P1`, `P2`) thực thi đồng thời bằng `threading.Thread`, trao đổi thông điệp bất đồng bộ qua 3 hàng đợi an toàn luồng (`queue.Queue`). Mỗi tiến trình duy trì song song hai loại đồng hồ logic:
- **Lamport Scalar Clock ($L_i$):** Một số nguyên đơn khởi tạo bằng `0`.
- **Vector Clock ($V_i$):** Mảng 3 phần tử `[0, 0, 0]` đại diện cho góc nhìn nhân quả của tiến trình $P_i$ đối với cả hệ thống.

## 2. Quy tắc cập nhật đồng hồ & Phát hiện xung đột đồng thời

1. **Sự kiện nội bộ (`LOCAL EVENT`) và gửi tin (`SEND MSG`):**
   - $L_i \leftarrow L_i + 1$
   - $V_i[i] \leftarrow V_i[i] + 1$
   - Khi gửi, tiến trình đính kèm bản sao `(L_i, list(V_i))` vào gói tin.
2. **Sự kiện nhận tin (`RECV MSG`) từ tiến trình $P_j$ mang nhãn $(L_m, V_m)$:**
   - **Kiểm tra quan hệ nhân quả / đồng thời (Concurrency Detection):**
     - $V_i \le V_m \iff \forall k,\; V_i[k] \le V_m[k]$
     - $V_i \ge V_m \iff \forall k,\; V_i[k] \ge V_m[k]$
     - Nếu **cả hai điều kiện đều sai** ($V_i \parallel V_m$), hai sự kiện là đồng thời (không có quan hệ nhân quả *happens-before*) và hệ thống ghi nhận cảnh báo `CONFLICT DETECTED`.
   - **Hợp nhất và tăng đồng hồ:**
     - $\forall k:\; V_i[k] \leftarrow \max(V_i[k], V_m[k])$, sau đó $V_i[i] \leftarrow V_i[i] + 1$.
     - $L_i \leftarrow \max(L_i, L_m) + 1$.

## 3. So sánh Lamport Clock và Vector Clock qua thực nghiệm

- **Lamport Clock:** Đảm bảo tính chất $a \to b \Rightarrow L(a) < L(b)$, chi phí gọn $O(1)$ nhưng **không thể phân biệt** hai sự kiện độc lập đồng thời với hai sự kiện có quan hệ nhân quả.
- **Vector Clock:** Đảm bảo tính chất hai chiều $a \to b \iff V(a) < V(b)$, nhờ đó phát hiện chính xác các xung đột đồng thời (`CONFLICT DETECTED`) giữa `P0, P1, P2`, đánh đổi bằng kích thước nhãn $O(N)$.
