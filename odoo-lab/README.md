# Odoo 19 Community — ERP Lab & Custom Module Development

Dự án thực hành triển khai **Odoo 19.0 Community** cùng **PostgreSQL 15** bằng **Docker Compose**, vận hành quy trình ERP liên thông (**Purchase-to-Pay**, **Order-to-Cash**) và phát triển 2 custom addon quản lý bằng Git.

---

## 1. Cấu trúc dự án

```text
odoo-lab/
├── compose.yaml
├── .env.example
├── .gitignore
├── config/
│   └── odoo.conf.example
├── addons/
│   ├── lab_equipment/          # Custom app quản lý thiết bị CNTT
│   └── lab_sale_extension/     # Mở rộng Sales Order (Internal Project Code)
├── docs/
│   ├── SRS.md                  # Đặc tả yêu cầu & ma trận truy vết
│   ├── SWD.md                  # Thiết kế kiến trúc, ORM & quy trình
│   ├── DATA_DICTIONARY.md      # Từ điển dữ liệu & Master Data
│   ├── ROLE_MATRIX.md          # Ma trận phân quyền & bảo mật ACL
│   ├── TEST_PLAN.md            # Kế hoạch & kết quả kiểm thử (UAT + Automated)
│   └── DEPLOYMENT.md           # Hướng dẫn triển khai, backup/restore & vận hành
└── README.md
```

---

## 2. Môi trường kiểm chứng & Image Digest

| Hạng mục | Thông số thực tế |
| :--- | :--- |
| **Hệ điều hành** | Microsoft Windows 11 Pro (Docker Desktop + WSL 2, Linux containers) |
| **Docker / Compose** | Docker `29.10.1` · Docker Compose `v5.8.1` |
| **Odoo Edition** | Odoo `19.0` Community (`Odoo Server 19.0-20261203`, giấy phép LGPL-3) |
| **Odoo Image Digest** | `odoo@sha256:bbd1adfd309c51fe0f37bb5393cd7af7daf4b0618abffefea7809659a33d73a0` |
| **PostgreSQL Image Digest** | `postgres@sha256:868b5ee219026c0f34c99d696d4494ccb3705cf1a18bed1e0b9de64d9c011ccd` |

---

## 3. Hướng dẫn chạy nhanh (Quick Start)

1. **Clone repository:**
   ```powershell
   git clone https://github.com/nhatpdh522133-lgtm/odoo-lab.git
   cd odoo-lab
   ```
2. **Tạo file cấu hình từ mẫu (không commit lên Git):**
   ```powershell
   Copy-Item .env.example .env
   Copy-Item config\odoo.conf.example config\odoo.conf
   ```
   * Chỉnh `ODOO_DB_PASSWORD` trong `.env` bằng chuỗi ngẫu nhiên dài (chữ và số).
   * Chỉnh `admin_passwd` trong `config/odoo.conf` bằng một mật khẩu mạnh khác.
3. **Khởi động Docker Compose:**
   ```powershell
   docker compose config --quiet
   docker compose up -d
   docker compose ps
   ```
4. **Truy cập Odoo:** Mở `http://localhost:8069` (hoặc `http://127.0.0.1:8069`), tạo database `odoo_lab` (bỏ chọn Demo Data, Country: `Vietnam`, Currency: `VND`).
5. **Cài đặt Custom Addons:** Bật Developer Mode → **Apps → Update Apps List** → cài `Lab Equipment` và `Lab Sales Extension` *(bỏ bộ lọc `Apps` để thấy `Lab Sales Extension`)*.

---

## 4. Lỗi còn tồn tại & giới hạn triển khai

* **Tương thích `pg_dump` 19.0 vs `postgres:15` khi Restore ZIP:** Image `odoo:19.0` đóng gói sẵn `pg_dump 19.0`, tự sinh dòng `SET transaction_timeout = 0;` (tham số chỉ có từ PostgreSQL 17+) trong `dump.sql`. Khi khôi phục trực tiếp vào `postgres:15` sẽ bị lỗi trừ khi loại bỏ dòng đó trong `dump.sql` (hoặc dùng `postgres:17+`). Chi tiết cách xử lý xem tại [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).
* **Phạm vi lab local đơn công ty:** Cấu hình hiện tại phục vụ môi trường local (`workers = 0`, `list_db = True`, bind `127.0.0.1:8069`, không HTTPS/reverse proxy, chưa áp dụng đa công ty hay tuân thủ hóa đơn điện tử/kế toán Việt Nam cho production).
* **Dữ liệu giả lập:** Toàn bộ thông tin công ty, đối tác, thuế 0% và chứng từ là dữ liệu mô phỏng học tập.

---

## 5. Tài liệu chi tiết

* [docs/SRS.md](docs/SRS.md) — Đặc tả yêu cầu & Traceability Matrix
* [docs/SWD.md](docs/SWD.md) — Thiết kế kiến trúc, ORM & Views
* [docs/DATA_DICTIONARY.md](docs/DATA_DICTIONARY.md) — Từ điển dữ liệu & Master Data
* [docs/ROLE_MATRIX.md](docs/ROLE_MATRIX.md) — Ma trận phân quyền & ACL
* [docs/TEST_PLAN.md](docs/TEST_PLAN.md) — Kế hoạch & kết quả kiểm thử UAT / Automated Test
* [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) — Hướng dẫn triển khai, Backup/Restore & Checklist Production
