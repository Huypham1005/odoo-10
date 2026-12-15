# Test Plan & Verification Report

## 1. Phạm vi kiểm thử

1. **Nghiệm thu quy trình ERP liên thông (P2P & O2C)** trên database `odoo_lab`.
2. **Kiểm thử thủ công (UAT)** cho 2 custom module (`lab_equipment`, `lab_sale_extension`) và vận hành (`OPS-T01`, `OPS-T02`).
3. **Kiểm thử tự động (`TransactionCase`)** trên database tách biệt `odoo_test` (không chạy test trên database nghiệp vụ).

---

## 2. Kết quả nghiệm thu quy trình ERP (Mục 8.4)

| Checkpoint | Kỳ vọng | Kết quả thực tế trên `odoo_lab` | Trạng thái |
| :--- | :--- | :--- | :---: |
| **Purchase (`P00001`)** | 10 `P001`, tổng trước thuế `1,000,000` | `P00001`: 10 `P001`, tổng `1,000,000 VND`, `invoiced` | PASS |
| **Sau Receipt** | `10 P001` on hand | Đã Validate phiếu nhập kho đủ `10/10` | PASS |
| **Sales (`S00001`)** | 3 `P001`, tổng trước thuế `450,000` | `S00001` từ CRM Opportunity, tổng `450,000 VND`, `invoiced` | PASS |
| **Sau Delivery** | `7 P001` on hand | Kiểm tra `stock_quant` nội bộ: **`On Hand P001 = 7.00`** | PASS |
| **Invoice / Bill** | Đúng partner, SL, giá, trạng thái | `HÓA Đ/2026/12/0001` (`1,000,000`, `posted/paid`) & `INV/2026/00001` (`450,000`, `posted/paid`) | PASS |
| **Phân quyền User** | User nghiệp vụ chỉ có quyền tối thiểu | 5 user nội bộ đúng nhóm quyền, không có Settings trừ Admin | PASS |

---

## 3. Kiểm thử tự động (`TransactionCase` — Mục 12.2)

* **File test:** [`addons/lab_equipment/tests/test_equipment.py`](../addons/lab_equipment/tests/test_equipment.py)
* **Database kiểm thử:** `odoo_test` (DB sạch, không Demo Data)
* **Lệnh thực thi:**
  ```powershell
  docker compose stop web
  docker compose run --rm web odoo -d odoo_test -i lab_equipment --test-enable --test-tags /lab_equipment --stop-after-init --no-http
  docker compose up -d web
  ```
* **Danh sách test case tự động:**
  * `test_total_value`: Kiểm tra `3 × 12,000,000 = 36,000,000` và tự cập nhật về `24,000,000` khi sửa `quantity = 2`.
  * `test_state_buttons`: Kiểm tra `action_start_use()` → `in_use`, `action_maintenance()` → `maintenance`, `action_available()` → `available`.
  * `test_internal_cannot_delete`: User `base.group_user` đọc được nhưng gọi `unlink()` bị chặn bởi `AccessError`.
  * `test_portal_cannot_read`: User `base.group_portal` gọi `read(['name'])` bị chặn bởi `AccessError`.

---

## 4. Bảng kiểm thử thủ công (UAT) & Vận hành

| ID | Mô tả thao tác | Kỳ vọng | Trạng thái / Ghi chú |
| :--- | :--- | :--- | :--- |
| `EQ-T01` | Cài `lab_equipment` trên DB sạch | App, 3 category mặc định, menu hiển thị | PASS (`Computers`, `Network Devices`, `Accessories`) |
| `EQ-T02` | Tạo `EQ-001` (`quantity=3`, `unit_price=12000000`) | `total_value = 36000000` | PASS (`EQ-001 Laptop Lab`, `36,000,000 VND`) |
| `EQ-T03` | Sửa `quantity=2` | `total_value = 24000000` | PASS (đã kiểm chứng qua `test_total_value`) |
| `EQ-T04` | Nhập `quantity=0` hoặc `-1` | Bị từ chối bởi `_positive_quantity` | PASS (ràng buộc `CHECK(quantity > 0)`) |
| `EQ-T05` | Nhập `unit_price=-1` | Bị từ chối bởi `_nonnegative_price` | PASS (ràng buộc `CHECK(unit_price >= 0)`) |
| `EQ-T06` | Tạo 2 thiết bị trùng `code` | Lần thứ hai bị từ chối bởi `_unique_code` | PASS (ràng buộc `UNIQUE(code)`) |
| `EQ-T07` | Chuyển `Maintenance` → lọc *Maintenance* | `EQ-001` hiển thị đúng bộ lọc | PASS (`state = maintenance`) |
| `EQ-T08` | Archive thiết bị | Ẩn ở danh sách mặc định, thấy trong *Archived* | PASS (`active = False`) |
| `EQ-T09` | Internal user thử Delete | Bị từ chối bởi ACL | PASS (xác nhận qua `test_internal_cannot_delete`) |
| `EQ-T10` | Portal user truy cập qua ORM | Bị từ chối bởi ACL (`AccessError`) | PASS (xác nhận qua `test_portal_cannot_read`) |
| `EQ-T11` | Upgrade module sau khi đổi label | Dữ liệu cũ vẫn giữ nguyên | PASS (qua CLI `-u lab_equipment`) |
| `EQ-T12` | Sửa tên category seed rồi upgrade | Tên đã sửa được giữ (`noupdate="1"`) | PASS |
| `SO-T01` | Nhập `PRJ-2026-001` trên `S00002` | Lưu & mở lại giữ đúng giá trị | PASS (`S00002`, `PRJ-2026-001`) |
| `SO-T02` | Duplicate quotation có project code | Đơn mới không tự sao chép mã (`copy=False`) | PASS |
| `SO-T03` | Confirm quotation `S00002` | Workflow Sales chuẩn tiếp tục (`state = sale`) | PASS (`S00002`, `100,000 VND`, `sale`) |
| `OPS-T01` | `docker compose down` rồi `up -d` (không `-v`) | DB và attachment vẫn còn | PASS (named volumes `db_data`, `odoo_data`) |
| `OPS-T02` | Backup ZIP `odoo_lab` và Restore sang `odoo_restore_test` | Số lượng record & attachment khớp 100% | **PASS (có ghi nhận bug tương thích PG19/PG15 bên dưới)** |

### Ghi nhận kết quả đối chiếu `OPS-T02` (`odoo_lab` vs `odoo_restore_test`)
* **Phát hiện thực tế:** `pg_dump 19.0` bên trong image `odoo:19.0` chèn dòng `SET transaction_timeout = 0;` (chỉ hỗ trợ từ PostgreSQL 17+) khiến restore trực tiếp vào `postgres:15` báo lỗi. Sau khi loại bỏ đúng dòng này trong `dump.sql` (giữ nguyên toàn bộ bảng dữ liệu và thư mục `filestore`), quá trình restore vào `odoo_restore_test` thành công 100%:
  * `purchase.order`: `2` vs `2` ✅
  * `sale.order`: `2` vs `2` ✅
  * `lab.equipment`: `1` vs `1` ✅
  * `ir.attachment` (có `store_fname` trên filestore): `565` vs `565` ✅
