# Deployment, Operations & Backup Guide

## 1. Thông tin bản dựng đã kiểm chứng

* **OS:** Microsoft Windows 11 Pro (Docker Desktop + WSL 2 backend, Linux containers)
* **Docker Engine:** `29.10.1` · **Docker Compose:** `v5.8.1`
* **Odoo Version:** `Odoo Server 19.0-20261203` (Community Edition)
* **Pinned Image Digests:**
  * `odoo:19.0`: `odoo@sha256:bbd1adfd309c51fe0f37bb5393cd7af7daf4b0618abffefea7809659a33d73a0`
  * `postgres:15`: `postgres@sha256:868b5ee219026c0f34c99d696d4494ccb3705cf1a18bed1e0b9de64d9c011ccd`

---

## 2. Triển khai môi trường Local

### 2.1. Chuẩn bị file cấu hình (không commit lên Git)
```powershell
Copy-Item .env.example .env
Copy-Item config\odoo.conf.example config\odoo.conf
```
Thay mật khẩu mẫu bằng 2 chuỗi ngẫu nhiên độc lập (`ODOO_DB_PASSWORD` trong `.env` và `admin_passwd` trong `config/odoo.conf`).

### 2.2. Khởi chạy & kiểm tra
```powershell
docker compose config --quiet
docker compose up -d
docker compose ps
docker compose exec web odoo --version
docker compose exec db pg_isready -U odoo -d postgres
```

### 2.3. Nâng cấp Custom Addon qua CLI
```powershell
docker compose stop web
docker compose run --rm web odoo -d odoo_lab -u lab_equipment --stop-after-init --no-http
docker compose up -d web
```
*(Luôn kiểm tra `$LASTEXITCODE` = `0` ngay sau lệnh `run` trước khi khởi động lại `web`.)*

---

## 3. Quy trình Backup & Restore

### 3.1. Sao lưu đồng bộ ZIP (DB + Filestore)
1. Truy cập `http://localhost:8069/web/database/manager`.
2. Chọn **Backup** ở database `odoo_lab`, nhập Master Password, chọn định dạng **ZIP (includes filestore)**.
3. Lưu tệp vào thư mục `backups/` (đã nằm trong `.gitignore`).

### 3.2. Lưu ý tương thích `pg_dump 19.0` → `postgres:15` khi Restore
* Image `odoo:19.0` sử dụng `pg_dump 19.0`, tạo ra dòng `SET transaction_timeout = 0;` ở đầu `dump.sql`. PostgreSQL 15 không hỗ trợ tham số này (chỉ có từ PostgreSQL 17+).
* **Giải pháp cho lab dùng `postgres:15`:** Loại bỏ đúng dòng `SET transaction_timeout = 0;` trong `dump.sql` (giữ nguyên định dạng xuống dòng LF và toàn bộ thư mục `filestore`), sau đó Restore vào database mới `odoo_restore_test` bằng tùy chọn *moved or copied* / *Neutralize*.
* **Khuyến nghị dài hạn:** Đồng bộ phiên bản `postgresql-client` trong container Odoo với major version của PostgreSQL server (hoặc dùng `postgres:17` nếu không bị ràng buộc cố định `postgres:15`).

### 3.3. SQL Dump phục vụ kiểm tra (chỉ DB, không thay thế ZIP backup)
```powershell
docker compose exec -T db pg_dump -U odoo -d odoo_lab -Fc -f /tmp/odoo_lab.dump
docker compose cp db:/tmp/odoo_lab.dump backups/odoo_lab.dump
docker compose exec db rm /tmp/odoo_lab.dump
```

---

## 4. Xử lý sự cố thường gặp

| Triệu chứng | Cách xử lý |
| :--- | :--- |
| Không thấy `Create Bill` trên form PO | Thay đổi UI Odoo 19: chọn PO ở màn hình danh sách → bấm **Create Bills** (hoặc tạo Bill từ Invoicing dùng *Auto-Complete*). |
| `Database restore error` khi restore ZIP | Kiểm tra `dump.sql` có dòng `SET transaction_timeout = 0;` do lệch phiên bản `pg_dump 19` và `postgres:15`. |
| Không thấy module custom trong Apps | Kiểm tra `addons_path`, restart `web`, bật Developer Mode → **Update Apps List**, bỏ bộ lọc `Apps`. |
| `Port already in use` | Đổi `ODOO_HTTP_PORT=8070` trong `.env` và chạy `docker compose up -d`. |

> **Cảnh báo:** Không chạy `docker compose down -v` khi xử lý lỗi thông thường vì cờ `-v` sẽ xóa toàn bộ named volumes (`db_data`, `odoo_data`).

---

## 5. Checklist trước khi đưa Production (Mục 13.6)

- [ ] Triển khai trên Linux server/VM chuyên dụng (không dùng Docker Desktop trên laptop).
- [ ] Đặt Reverse Proxy HTTPS (Nginx/Caddy), cấu hình `proxy_mode = True` và route WebSocket/gevent đúng theo số `workers`.
- [ ] Tách PostgreSQL admin role khỏi application role (app role không phải superuser, không `CREATEDB`).
- [ ] Đặt `list_db = False`, cố định `dbfilter`, chặn đường dẫn `/web/database/manager` tại proxy.
- [ ] Dùng secret manager thay cho file `.env` thuần; thiết lập lịch backup tự động mã hóa + off-site + restore drill định kỳ.
- [ ] Tách môi trường Dev / Test / Staging / Production; giám sát CPU/RAM/disk, DB connections, cron và mail queue.
