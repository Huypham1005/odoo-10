# Role Matrix & Access Control Policy

## 1. Ma trận tài khoản nội bộ trên `odoo_lab`

Hệ thống áp dụng nguyên tắc **quyền tối thiểu (least privilege)**: nhân viên nghiệp vụ không được cấp quyền *Administration / Settings*.

| Vai trò | Login trên `odoo_lab` | Nhóm quyền Odoo (XML ID đã kiểm chứng) | Phạm vi nghiệp vụ |
| :--- | :--- | :--- | :--- |
| **Administrator (Root)** | `nhat@gmail.com` | `base.group_system` + Manager các app | Quản trị hệ thống, cấu hình ban đầu |
| **ERP Administrator** | `ERPadministrator@gmail.com` | `base.group_system` | Cài addon, quản trị kỹ thuật |
| **Salesperson** | `Salesperson@gmail.com` | `base.group_user`, `sales_team.group_sale_salesman_all_leads` | Tạo báo giá và đơn bán |
| **Purchase officer** | `Purchaseofficer@gmail.com` | `base.group_user`, `purchase.group_purchase_user` | Lập RFQ và PO |
| **Warehouse operator** | `Warehouseoperato@gmail.com` | `base.group_user`, `stock.group_stock_user` | Nhập/xuất kho, không có quyền kế toán |
| **Finance officer** | `Financeofficer@gmail.com` | `base.group_user`, `account.group_account_invoice` | Lập hóa đơn & theo dõi thanh toán |
| **Portal user** | *(Kiểm thử bằng `equipment_test_portal`)* | `base.group_portal` | Người dùng ngoài, không truy cập dữ liệu nội bộ |

---

## 2. Phân quyền ACL cho Custom Module `lab_equipment`

Khai báo trong [`addons/lab_equipment/security/ir.model.access.csv`](../addons/lab_equipment/security/ir.model.access.csv):

| Model | Nhóm quyền (`group_id`) | Read | Write | Create | Unlink (Delete) | Ghi chú |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| `lab.equipment.category` | `base.group_user` | 1 | 1 | 1 | **0** | Dùng Archive thay cho xóa |
| `lab.equipment` | `base.group_user` | 1 | 1 | 1 | **0** | Không cho user nội bộ xóa bản ghi |
| `lab.equipment.category` | `base.group_portal` | **0** | **0** | **0** | **0** | Không khai báo ACL → bị từ chối bằng `AccessError` |
| `lab.equipment` | `base.group_portal` | **0** | **0** | **0** | **0** | Không khai báo ACL → bị từ chối bằng `AccessError` |

---

## 3. Chính sách bảo mật cho `lab_sale_extension`

* Không tạo thêm ACL mới để tránh vô tình mở rộng quyền trên `sale.order`.
* Tái sử dụng hoàn toàn ACL và Record Rules sẵn có của module `sale` / `sale_management`.
* Lưu ý giới hạn: trường `lab_project_code` chưa giới hạn `groups` ở mức field; mọi user có quyền đọc `sale.order` qua ORM đều đọc được trường này.

---

## 4. Lưu ý mở rộng bảo mật cho môi trường đa công ty / phê duyệt

* Hiện tại lab vận hành đơn công ty (mọi internal user dùng chung danh mục thiết bị).
* Khi mở rộng đa công ty cần thêm `company_id` bắt buộc, cấu hình Record Rule toàn cục `[('company_id', 'in', company_ids)]`, bật `check_company=True` và kiểm thử 2 công ty riêng biệt.
* Không dùng `sudo()` để lách lỗi quyền; mọi quy tắc phê duyệt trạng thái phải kiểm tra tại server (business methods), không chỉ ẩn nút trên giao diện.
