# Software Requirements Specification (SRS)

**Dự án:** Odoo ERP 19 Community — Triển khai Docker và phát triển Custom Module  
**Phạm vi:** Doanh nghiệp thương mại/sản xuất nhỏ giả lập (`ABC Trading & Manufacturing`, đơn công ty, tiền tệ `VND`).

---

## 1. Mục tiêu hệ thống

1. Triển khai môi trường Odoo 19.0 Community + PostgreSQL 15 bằng Docker Compose có khả năng tái lập và lưu trữ bền vững (persistent volumes).
2. Vận hành quy trình ERP liên thông trên các module chuẩn: **Contacts, CRM, Sales, Purchase, Inventory, Invoicing**.
3. Phát triển và kiểm thử 2 custom addon độc lập, quản lý mã nguồn theo quy chuẩn Git (branch, Pull Request, không chứa secret):
   * `lab_equipment`: Quản lý danh mục thiết bị CNTT nội bộ (độc lập với Inventory và Kế toán tài sản cố định).
   * `lab_sale_extension`: Mở rộng `sale.order` bằng cơ chế kế thừa (`_inherit`) để bổ sung mã dự án nội bộ mà không sửa mã nguồn lõi.

---

## 2. Yêu cầu chức năng (Functional Requirements)

### 2.1. Quy trình ERP chuẩn
* **ERP-P2P:** Tạo RFQ → Confirm thành PO (`10 P001` từ `SUP001`, đơn giá `100,000 VND`, tổng `1,000,000 VND`) → Nhập kho (Receipt Validate, tồn `On Hand = 10`) → Lập Vendor Bill, Post và thanh toán.
* **ERP-O2C:** Tạo CRM Opportunity cho `CUS001` → Quotation (`3 P001`, đơn giá `150,000 VND`, tổng `450,000 VND`, chính sách xuất hóa đơn theo *Delivered quantities*) → Confirm SO → Giao hàng (Delivery Validate, tồn `On Hand = 7`) → Lập Customer Invoice, Post và thanh toán.

### 2.2. Custom Module `lab_equipment`
* **REQ-01:** Khai báo nhóm thiết bị (`lab.equipment.category`) có tên duy nhất và thiết bị (`lab.equipment`) có mã (`code`) duy nhất.
* **REQ-02:** Mỗi thiết bị thuộc một nhóm (`category_id`), có tên, ngày mua (`purchase_date`), số lượng (`quantity`) và đơn giá VND (`unit_price`).
* **REQ-03:** Tự động tính tổng giá trị `total_value = quantity × unit_price` (lưu trữ `store=True`, làm tròn theo `currency_id`); ràng buộc SQL `quantity > 0` và `unit_price >= 0`.
* **REQ-04:** Quản lý 3 trạng thái `Available`, `In Use`, `Maintenance` kèm nút chuyển trạng thái; hỗ trợ tìm kiếm, lọc (*Maintenance*, *Archived*) và gom nhóm theo *Category* / *Status*.
* **REQ-05:** Phân quyền ACL: User nội bộ (`base.group_user`) được đọc/thêm/sửa, **không được xóa** (`perm_unlink=0`), cho phép lưu trữ (`active=False` / Archive); Portal user (`base.group_portal`) không có quyền truy cập. Nạp sẵn 3 nhóm thiết bị mặc định (`noupdate="1"`).

### 2.3. Custom Module `lab_sale_extension`
* **REQ-SO-01:** Thêm trường `lab_project_code` (*Internal Project Code*, `copy=False`, `index=True`) vào model `sale.order` và hiển thị ngay sau trường `partner_id` trên form `sale.view_order_form`. Không tự sao chép khi Duplicate đơn và không làm ảnh hưởng quy trình Sales chuẩn.

---

## 3. Yêu cầu phi chức năng (Non-Functional Requirements)

* **NFR-01 (Persistence):** Dữ liệu database và filestore tồn tại sau khi chạy `docker compose down` và `docker compose up -d`.
* **NFR-02 (Backup/Restore):** Có thể sao lưu đồng bộ định dạng ZIP (DB + filestore) và khôi phục sang database mới mà dữ liệu cùng tệp đính kèm khớp hoàn toàn.
* **NFR-03 (Security):** Không mở cổng PostgreSQL ra host; Odoo chỉ bind `127.0.0.1:8069`; không lưu mật khẩu thật hoặc dump DB trong Git.

---

## 4. Ma trận truy vết (Traceability Matrix)

| Requirement ID | Thành phần thiết kế / Mã nguồn | Test Case ID |
| :--- | :--- | :--- |
| `ERP-P2P` | `purchase`, `stock`, `account` (Odoo chuẩn) | Checkpoint Purchase, Receipt, Bill |
| `ERP-O2C` | `crm`, `sale_management`, `stock`, `account` | Checkpoint Sales, Delivery, Invoice |
| `REQ-01` | `addons/lab_equipment/models/equipment.py` (`_unique_name`, `_unique_code`) | `EQ-T01`, `EQ-T06` |
| `REQ-02` | `addons/lab_equipment/models/equipment.py`, `views/equipment_views.xml` | `EQ-T01`, `EQ-T02` |
| `REQ-03` | `_compute_total_value`, `_positive_quantity`, `_nonnegative_price` | `EQ-T02`..`EQ-T05`, `test_total_value` |
| `REQ-04` | `state`, `action_*`, `view_equipment_form`, `view_equipment_search` | `EQ-T07`, `test_state_buttons` |
| `REQ-05` | `security/ir.model.access.csv`, `data/category_data.xml` (`noupdate="1"`) | `EQ-T08`..`EQ-T12`, `test_internal_cannot_delete`, `test_portal_cannot_read` |
| `REQ-SO-01` | `addons/lab_sale_extension/models/sale_order.py`, `views/sale_order_views.xml` | `SO-T01`, `SO-T02`, `SO-T03` |
| `NFR-01` | `compose.yaml` (`db_data`, `odoo_data` named volumes) | `OPS-T01` |
| `NFR-02` | Database Manager ZIP Backup & Restore | `OPS-T02` |
