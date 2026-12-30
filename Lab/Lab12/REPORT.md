# BÁO CÁO THIẾT KẾ — LAB 12: DISTRIBUTED FILE SYSTEM (NFS / HDFS) SIMULATOR

- **Trường:** Khoa Công nghệ Thông tin 2, Học viện Công nghệ Bưu chính Viễn thông - Phân viện Thành phố Hồ Chí Minh
- **Môn học phần:** INT1405 Hệ thống Phân tán
- **Sinh viên thực hiện:** Võ Gia Huy — **MSSV:** `N23DCCN163` — **Email:** `n23dccn163@student.ptithcm.edu.vn`
- **Chương / Bài giảng:** Lecture 12 — Distributed File Systems (NFS & HDFS)

---

## 1. Kiến trúc hệ thống (TCP Sockets: VFS Metadata Server + 3 DataNodes + 3 Clients)

Hệ thống kết hợp các cơ chế cốt lõi của **NFS** (Opaque File Handles, VFS Lookup, Close-to-Open Caching với TTL `mtime`) và **HDFS** (chia khối dữ liệu thành các chunk cố định, nhân bản `2x` trên nhiều DataNode độc lập và tự động khôi phục khi một DataNode gặp sự cố):

```mermaid
flowchart TB
    subgraph Clients["3 DFS Clients (Local Cache + TTL)"]
        C1["Client_1 (Writer)"]
        C2["Client_2 (TTL Reader)"]
        C3["Client_3 (Failover Reader)"]
    end

    MS["VFS / Metadata Server (NameNode + NFS RPC)"]

    subgraph DNs["3 HDFS DataNode TCP Servers (2x Chunk Replication)"]
        DN1["DN1 (Crash Target)"]
        DN2["DN2"]
        DN3["DN3"]
    end

    C1 & C2 & C3 -- "RPC: CREATE / LOOKUP / GETATTR / WRITE_CLOSE / GET_BLOCK_LOCATIONS" --> MS
    MS -- "PUT_CHUNK / PING / Re-replicate" --> DN1 & DN2 & DN3
    C2 & C3 -- "GET_CHUNK (with automatic failover)" --> DN1 & DN2 & DN3
```

## 2. Opaque File Handle & Bảng ánh xạ VFS

- Khi tạo tệp qua RPC `CREATE`, `VFSMetadataServer` cấp phát số `inode` duy nhất và sinh **Opaque File Handle** dạng `FH-<inode>-<generation>-<sha256_prefix>`.
- Client không thao tác trực tiếp bằng đường dẫn ở các lệnh đọc/ghi về sau mà phân giải một lần qua RPC `LOOKUP(path) -> fh`, rồi dùng `fh` cho `GETATTR`, `WRITE_CLOSE` và `GET_BLOCK_LOCATIONS`.

## 3. Bộ đệm Close-to-Open & Kiểm định thuộc tính TTL (`mtime`)

- **Close-to-Open Semantics:** Khi `Client_1` gọi `write_local()`, dữ liệu được giữ trong bộ đệm ghi cục bộ (`dirty_buffers`) và chỉ đẩy lên máy chủ khi gọi `close(fh)`. Khi đóng tệp, máy chủ ghi các chunk mới, tăng `version` và cập nhật `mtime`.
- **TTL Attribute Validation:** `Client_2` giữ bản sao bộ đệm kèm mốc thời gian `validated_at` và ngưỡng `attr_ttl_seconds`.
  - Trước khi hết TTL: trả trực tiếp từ bộ đệm (`CACHE_HIT`).
  - Sau khi hết TTL: gửi RPC `GETATTR(fh)` đối chiếu `mtime` trên máy chủ. Nếu `mtime` thay đổi, client hủy bản đệm cũ (`CACHE_INVALIDATED_RELOAD`) và tải lại dữ liệu phiên bản mới từ các DataNode.

## 4. Cắt khối HDFS 2x & Phục hồi khi DataNode gặp sự cố

- Nội dung tệp được cắt thành các khối `chunk_size = 32 bytes`, mỗi khối được ghi đồng thời lên **2 DataNode khác nhau** (`replication_factor = 2`) theo vòng xoay round-robin.
- Khi bơm lỗi dừng đột ngột `DN1` (`dn1.crash()`):
  1. **Client Failover Read:** `Client_3` đọc từng chunk; khi gặp `DN1` không phản hồi, client tự động chuyển sang bản sao còn sống trên `DN2` hoặc `DN3` và ghép lại đúng toàn bộ nội dung tệp.
  2. **Re-Replication Recovery:** Máy chủ Metadata rà soát các chunk bị giảm độ dự phòng xuống 1 bản sao và sao chép lại giữa hai nút sống (`DN2 <-> DN3`), khôi phục lại mức nhân bản `2x`.
