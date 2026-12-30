# Bài tập 12 — Distributed File System (NFS / HDFS) Simulator

## (A) Thông tin chung

| Hạng mục | Thông tin chi tiết |
| :--- | :--- |
| **Trường / Khoa** | Khoa Công nghệ Thông tin 2, Học viện Công nghệ Bưu chính Viễn thông - Phân viện Thành phố Hồ Chí Minh |
| **Môn học phần** | INT1405 Hệ thống Phân tán |
| **Mã sinh viên** | `N23DCCN163` |
| **Họ và tên** | Võ Gia Huy |
| **Email trường cung cấp** | `n23dccn163@student.ptithcm.edu.vn` *(tài khoản GitHub tạo repo: `vgh203`)* |
| **Nhóm bài tập** | Group 1 — Attendance Labs (Bài tập cuối Lecture 12) |

---

## (B) Mô tả bài tập, Hướng dẫn cài đặt & Minh chứng thực thi

### 1. Thông tin mô tả bài tập (Chương 12 — Lecture 12: Distributed File Systems)

- **Tên bài tập:** Distributed File System (NFS/HDFS) Simulator.
- **Mục tiêu & Yêu cầu kỹ thuật như đã giao:**
  1. **Kiến trúc TCP Socket:** Xây dựng máy chủ **VFS / Metadata Server**, **3 DataNode** lưu khối dữ liệu, và **3 Client** giao tiếp qua TCP Sockets.
  2. **NFS Opaque File Handle & RPC VFS Lookup:** Sinh tay cầm tệp mờ (*Opaque File Handle*) dạng `FH-<inode>-<gen>-<hash>` và duy trì bảng tra cứu VFS (`CREATE`, `LOOKUP`, `GETATTR`, `WRITE_CLOSE`).
  3. **Close-to-Open Caching & Kiểm định TTL (`mtime`):** Client lưu bộ đệm cục bộ theo TTL; dữ liệu sửa đổi được đẩy lên server khi gọi `close()`; khi TTL hết hạn, client gọi RPC `GETATTR` so sánh `mtime`, tự động hủy đệm cũ (*cache invalidation*) và tải lại phiên bản mới.
  4. **Cắt khối HDFS 2x & Phục hồi sự cố DataNode:** Cắt tệp thành các chunk cố định (`32B`), nhân bản `2x` trên 3 DataNodes; khi `DN1` gặp sự cố (`crash`), client tự động chuyển hướng đọc sang bản sao dự phòng (`DN2/DN3`) và Metadata Server tái nhân bản khôi phục hệ số `2x`.
- **Sản phẩm bàn giao (Key Deliverables):**
  - Mã nguồn VFS/Metadata Server, DataNodes, DFS Clients và bộ test tự động ([`metadata_server.py`](./metadata_server.py), [`datanode.py`](./datanode.py), [`client.py`](./client.py), [`protocol.py`](./protocol.py), [`main.py`](./main.py), [`test_lab12.py`](./test_lab12.py)).
  - Nhật ký tương tác RPC đầy đủ 3 giai đoạn.
  - Báo cáo thiết kế ([`REPORT.md`](./REPORT.md)).
- **Thang điểm đánh giá (Grading Rubric):**
  - NFS File Handle & RPC VFS Lookup Implementation: **30%**
  - Close-to-Open Caching & TTL Attribute Validation: **30%**
  - HDFS Chunk Slicing & Replication Recovery: **25%**
  - Design Report & Console Trace: **15%**

---

### 2. Cấu trúc thư mục dự án

```text
.
├── protocol.py                          # Giao thức đóng gói khung TCP JSON RPC (4-byte length prefix)
├── datanode.py                          # Máy chủ HDFS DataNode TCP lưu trữ chunks & giả lập crash
├── metadata_server.py                   # Máy chủ VFS/Metadata Server (File Handle, VFS Lookup, 2x Replication & Recovery)
├── client.py                            # Lớp DFSClient (Close-to-Open buffer, TTL mtime cache, Failover Read)
├── main.py                              # Kịch bản mô phỏng đầu-cuối 1 Metadata Server + 3 DataNodes + 3 Clients
├── test_lab12.py                        # Bộ kiểm thử tự động pytest (5 test cases)
├── REPORT.md                            # Báo cáo thiết kế kiến trúc hệ thống tệp phân tán NFS/HDFS
├── requirements.txt                     # Danh sách thư viện kiểm thử (pytest)
├── screenshots/
│   ├── lab12_dfs_part1.png              # Ảnh chụp màn hình Phase 1 (File Handle, 2x Chunks) & Phase 2 (Close-to-Open TTL)
│   ├── lab12_dfs_trace.png              # Ảnh chụp màn hình Phase 3 (DN1 Crash Failover & 2x Re-Replication)
│   └── lab12_pytest_results.png         # Ảnh chụp màn hình kết quả pytest (5/5 PASSED)
└── README.md                            # Tài liệu hướng dẫn và thông tin nộp bài
```

---

### 3. Hướng dẫn cài đặt và chạy chương trình

#### Yêu cầu môi trường
- **Python 3.8+**
- Thư viện: `pytest` (dùng chạy bộ test tự động; chạy `main.py` chỉ dùng thư viện chuẩn Python).

#### Các bước cài đặt & thực thi
1. Clone repository và cài đặt `pytest`:
   ```bash
   git clone https://github.com/vgh203/INT1405-Lab12-Distributed-File-System.git
   cd INT1405-Lab12-Distributed-File-System
   pip install -r requirements.txt
   ```
2. **Cách 1 — Chạy kịch bản mô phỏng TCP Socket 3 giai đoạn:**
   ```bash
   python main.py
   ```
3. **Cách 2 — Chạy bộ kiểm thử tự động Pytest:**
   ```bash
   python -m pytest -v test_lab12.py
   ```

---

### 4. Ảnh chụp màn hình minh chứng chương trình đã chạy

#### 4.1. Phase 1 (Opaque File Handle & 2x Chunk Slicing) & Phase 2 (Close-to-Open TTL Invalidation)
![Lab 12 DFS Execution Part 1](./screenshots/lab12_dfs_part1.png)

#### 4.2. Phase 3 (DataNode DN1 Crash, Client Failover Read & 2x Re-Replication Recovery)
![Lab 12 DFS Execution Trace](./screenshots/lab12_dfs_trace.png)

#### 4.3. Kết quả bộ kiểm thử tự động Pytest (5/5 PASSED)
![Lab 12 Pytest Results](./screenshots/lab12_pytest_results.png)

> Xem thêm sơ đồ kiến trúc và phân tích cơ chế tại [`REPORT.md`](./REPORT.md).
