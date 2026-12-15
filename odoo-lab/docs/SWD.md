# Software Design Document (SWD)

## 1. Kiến trúc triển khai Docker Compose

Hệ thống chạy 2 container độc lập trong mạng nội bộ Docker Compose, kết nối qua DNS nội bộ `db:5432`, chỉ công bố cổng web ra `127.0.0.1:8069`:

```mermaid
flowchart LR
    Browser["Web Browser (127.0.0.1:8069)"] --> Web["Odoo 19.0 Community (web)"]
    Addons["./addons (Bind Mount)"] -.-> Web
    Conf["./config/odoo.conf (:ro)"] -.-> Web
    Web --> OdooData["odoo_data (Filestore Volume)"]
    Web -->|"TCP 5432 (Compose DNS: db)"| DB["PostgreSQL 15 (db)"]
    DB --> DBData["db_data (PGDATA Volume)"]
```

---

## 2. Thiết kế quy trình nghiệp vụ liên thông

### 2.1. Luồng Order-to-Cash (O2C)
```mermaid
flowchart LR
    CRM["CRM Opportunity"] --> QT["Quotation"] --> SO["Sales Order"] --> DEL["Delivery (On Hand -3)"] --> INV["Customer Invoice"] --> PAY["Payment (Paid)"]
```

### 2.2. Luồng Purchase-to-Pay (P2P)
```mermaid
flowchart LR
    RFQ["Request for Quotation"] --> PO["Purchase Order"] --> REC["Receipt (On Hand +10)"] --> BILL["Vendor Bill"] --> BPAY["Payment (Paid)"]
```

### 2.3. Chuyển trạng thái thiết bị (`lab.equipment`)
```mermaid
stateDiagram-v2
    [*] --> available : Default
    available --> in_use : action_start_use()
    available --> maintenance : action_maintenance()
    in_use --> maintenance : action_maintenance()
    in_use --> available : action_available()
    maintenance --> available : action_available()
    maintenance --> in_use : action_start_use()
```

---

## 3. Thiết kế ORM & Data Model

### 3.1. Module `lab_equipment`
```mermaid
classDiagram
    class EquipmentCategory {
        +_name = "lab.equipment.category"
        +Char name [required, UNIQUE]
        +Boolean active [default=True]
        +One2many equipment_ids
    }
    class Equipment {
        +_name = "lab.equipment"
        +Char code [required, UNIQUE, copy=False, index=True]
        +Char name [required]
        +Many2one category_id [required, ondelete=restrict]
        +Date purchase_date [default=today]
        +Integer quantity [required, CHECK > 0]
        +Many2one currency_id [default=base.VND, readonly=True]
        +Monetary unit_price [required, CHECK >= 0]
        +Monetary total_value [compute, store=True]
        +Selection state [available|in_use|maintenance]
        +Text note
        +Boolean active [default=True]
        +action_start_use()
        +action_maintenance()
        +action_available()
    }
    EquipmentCategory "1" --> "0..*" Equipment : category_id
```

**Điểm kỹ thuật chuẩn Odoo 19:**
* Sử dụng `models.Constraint(...)` thay cho `_sql_constraints` cũ.
* Sử dụng thẻ `<list>` và `view_mode="list,form"` thay cho `<tree>`, cùng biểu thức `invisible="state == '...'"` thay cho `attrs`.
* Dữ liệu danh mục mẫu nạp trong `<data noupdate="1">` (`category_computer`, `category_network`, `category_accessories`) để không ghi đè chỉnh sửa của người dùng khi nâng cấp module.

### 3.2. Module `lab_sale_extension`
* **Model inheritance:** Mở rộng trực tiếp `sale.order` bằng `_inherit = 'sale.order'` (không khai báo `_name`) để tái sử dụng toàn bộ ACL và Record Rules sẵn có của Sales.
* **Field bổ sung:** `lab_project_code = fields.Char(string='Internal Project Code', copy=False, index=True)`.
* **View inheritance:** Kế thừa `sale.view_order_form`, dùng XPath `//field[@name='partner_id']` với `position="after"` để chèn `<field name="lab_project_code"/>`.
