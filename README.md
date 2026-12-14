# odoo-10: Odoo 19 Community bằng Docker

Bài làm cá nhân môn Công nghệ phần mềm (Phạm Quang Huy).

## Nội dung repo
- `compose.yaml`: chạy Odoo 19 và PostgreSQL 15 bằng Docker Compose
- `config/odoo.conf.example`: file cấu hình mẫu
- `.env.example`: biến môi trường mẫu
- `addons/lab_equipment`: module tự viết, quản lý thiết bị CNTT

## Cách chạy
1. Cài Docker Desktop (bật WSL 2 trên Windows).
2. Sao chép `.env.example` thành `.env`, đổi mật khẩu.
3. Sao chép `config/odoo.conf.example` thành `config/odoo.conf`, đổi `admin_passwd`.
4. Chạy: `docker compose up -d`
5. Mở http://localhost:8069, tạo database, bỏ chọn Demo Data.
6. Bật Developer Mode, vào Apps, bấm Update Apps List, tìm "Lab Equipment" và cài.

## Không đưa lên Git
`.env`, `config/odoo.conf` (chứa mật khẩu), file backup, dữ liệu Odoo.
