# Data Dictionary & Master Data

## 1. Quy ước quản trị danh mục

* Phân tách rõ **Master Data** (đối tác, sản phẩm, kho, danh mục thiết bị) và **Transaction Data** (PO, SO, phiếu kho, hóa đơn).
* Không trùng lặp mã nội bộ; hạn chế xóa dữ liệu đã phát sinh chứng từ (ưu tiên **Archive**).
* Dùng External ID ổn định khi Import CSV UTF-8; không dùng thông tin cá nhân/MST thật trong dữ liệu lab.

---

## 2. Master Data chuẩn (ERP Core)

### 2.1. Công ty & Kho
| Hạng mục | Giá trị |
| :--- | :--- |
| Tên công ty | `ABC Trading & Manufacturing.` |
| Quốc gia / Tiền tệ / Múi giờ | `Vietnam` / `VND` / `Asia/Ho_Chi_Minh` |
| Kho mặc định | `WH` (Short Name: `WH`) |
| Nhóm sản phẩm | `IT`, `IT / Accessories` |

### 2.2. Đối tác (`res.partner`)
| External ID mẫu | Reference (`ref`) | Tên (`name`) | Email (`email`) | Loại |
| :--- | :--- | :--- | :--- | :--- |
| `lab_data.partner_cus001` | `CUS001` | `Cong ty Khach hang ABC` | `buyer@example.test` | Company |
| `lab_data.partner_sup001` | `SUP001` | `Nha cung cap XYZ` | `supplier@example.test` | Company |

### 2.3. Sản phẩm (`product.template`)
| Mã (`default_code`) | Tên (`name`) | Loại (`type` / Track Inventory) | Giá mua (VND) | Giá bán (VND) | Chính sách hóa đơn |
| :--- | :--- | :--- | :---: | :---: | :--- |
| `P001` | `Chuot USB` | Goods + Track Inventory | `100,000` | `150,000` | Delivered quantities |
| `P002` | `Ban phim USB` | Goods + Track Inventory | `200,000` | `300,000` | Ordered quantities |
| `KIT-01` | `Bo ban phim va chuot` | Goods + Track Inventory | `0` | `430,000` | Ordered quantities |
| `SV001` | `Dich vu lap dat` | Service | `0` | `100,000` | Ordered quantities |

---

## 3. Từ điển dữ liệu Custom Addons

### 3.1. Model `lab.equipment.category`
| Trường | Kiểu Odoo | Ràng buộc / Mặc định | Mô tả |
| :--- | :--- | :--- | :--- |
| `name` | `Char` | `required=True`, `UNIQUE(name)` | Tên nhóm thiết bị |
| `active` | `Boolean` | `default=True` | Hỗ trợ Archive thay cho Delete |
| `equipment_ids` | `One2many` | `lab.equipment` (`category_id`) | Danh sách thiết bị thuộc nhóm |

*Seed data mặc định (`noupdate="1"`):* `Computers`, `Network Devices`, `Accessories`.

### 3.2. Model `lab.equipment`
| Trường | Kiểu Odoo | Ràng buộc / Mặc định | Mô tả |
| :--- | :--- | :--- | :--- |
| `code` | `Char` | `required=True`, `copy=False`, `index=True`, `UNIQUE(code)` | Mã thiết bị duy nhất (vd: `EQ-001`) |
| `name` | `Char` | `required=True` | Tên thiết bị (vd: `Laptop Lab`) |
| `category_id` | `Many2one` | `required=True`, `ondelete='restrict'` | Nhóm thiết bị |
| `purchase_date` | `Date` | `default=context_today` | Ngày mua thiết bị |
| `quantity` | `Integer` | `required=True`, `default=1`, `CHECK(quantity > 0)` | Số lượng |
| `currency_id` | `Many2one` | `res.currency`, `default=base.VND`, `readonly=True` | Tiền tệ cố định VND |
| `unit_price` | `Monetary` | `required=True`, `default=0.0`, `CHECK(unit_price >= 0)` | Đơn giá (VND) |
| `total_value` | `Monetary` | `compute='_compute_total_value'`, `store=True` | Tổng giá trị (`quantity × unit_price`) |
| `state` | `Selection` | `available` / `in_use` / `maintenance` (`default='available'`) | Trạng thái thiết bị |
| `note` | `Text` | — | Ghi chú bổ sung |
| `active` | `Boolean` | `default=True` | Hỗ trợ Archive |

### 3.3. Trường mở rộng trên `sale.order` (`lab_sale_extension`)
| Trường | Kiểu Odoo | Thuộc tính | Mô tả |
| :--- | :--- | :--- | :--- |
| `lab_project_code` | `Char` | `copy=False`, `index=True` | Mã dự án nội bộ (vd: `PRJ-2026-001`), không sao chép khi Duplicate đơn |
