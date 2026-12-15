# odoo-lab: Triển khai Odoo 19 Community bằng Docker & Custom Modules

Bài làm cá nhân môn **Công nghệ phần mềm** — **Nguyễn Quốc Trung** (`036207007672`).

## 1. Các thành phần quản lý trong Git Repository
- `compose.yaml`: Cấu hình Docker Compose triển khai **Odoo 19.0** và **PostgreSQL 15** kèm persistent volume.
- `.env.example`: Tệp biến môi trường mẫu kết nối cơ sở dữ liệu PostgreSQL.
- `config/odoo.conf.example`: Tệp cấu hình Odoo mẫu (`addons_path`, `db_host`, `admin_passwd` mẫu).
- `.gitignore`: Loại trừ các tệp nhạy cảm và dữ liệu phát sinh cục bộ (`.env`, `config/odoo.conf`, `backups/`, dữ liệu volume PostgreSQL/Odoo filestore, `__pycache__/`).
- `addons/lab_equipment/`: Custom module quản lý thiết bị (model, views, phân quyền `ir.model.access.csv`, dữ liệu mẫu và unit tests).
- `addons/lab_sale_extension/`: Custom module mở rộng `sale.order`, bổ sung trường **Internal Project Code**.

## 2. Hướng dẫn chạy nhanh
1. Sao chép `.env.example` thành `.env` và `config/odoo.conf.example` thành `config/odoo.conf`, cập nhật mật khẩu.
2. Chạy `docker compose up -d` và mở `http://localhost:8069`.
3. Tạo database `odoo_lab`, bật **Developer Mode**, vào **Apps** → **Update Apps List**, tìm và cài đặt `Lab Equipment` cùng `Lab Sale Extension`.
