# Hướng Dẫn Gán Nhãn Dữ Liệu Xếp Hạng Task (MF06 – Mốc G1)

**Task:** `[T12][S2][TV4][MF06] Chốt tập dữ liệu và nhãn xếp hạng G1`  
**Phụ trách:** TV4  
**Phiên bản:** G1-v1.0

---

## 1. Mục tiêu bài toán
Cho một **ngữ cảnh làm việc (`context`)** gồm ghi chú công việc (`note_text`), người thực hiện (`user_id`), dự án ngữ cảnh (`project_id`) và thời điểm (`created_at`), mô hình cần xếp hạng danh sách **ứng viên task (`candidates`)** để gợi ý **Top 3 task phù hợp nhất** (hoặc từ chối gợi ý nếu không đủ căn cứ / `no-match`).

## 2. Quy ước cấu trúc dữ liệu
* **`contexts.csv`**: Danh sách ngữ cảnh (`context_id`, `created_at`, `source_group`, `user_id`, `project_id`, `note_text`, `is_no_match`, `is_cold_start`).
* **`candidates.csv`**: Kho ứng viên task (`task_id`, `project_id`, `project_name`, `task_name`, `task_desc`, `allowed_users`).
* **`pairs.csv`**: Tập cặp `(context_id, task_id)` kèm nhãn `label`, phân loại `neg_type` và lý do `reason`.
* **`splits.csv`**: Bảng ánh xạ `context_id` → `train` / `val` / `test`.

## 3. Quy tắc gán nhãn (`label` và `neg_type`)

| `label` | `neg_type` | Định nghĩa & Tiêu chí nhận diện | Ví dụ minh họa |
|---|---|---|---|
| **`1`** | `pos` | Task khớp rõ ràng với hành động, hạng mục nghiệp vụ trong `note_text` và nằm trong phạm vi dự án/phân công hợp lệ của người dùng. | Note: *"Triển khai code nút Start/Stop trong Timer Module"* → Task: `Triển khai code nút Start/Stop` (`PRJ-02`). |
| **`0`** | `hard_neg` | **Mẫu âm khó:** Task rất dễ gây nhầm lẫn vì trùng dự án, trùng tên/gần giống tên, cùng mô-đun nhưng khác hành động, hoặc cùng hành động nhưng khác mô-đun. | Cùng dự án `PRJ-02`, cùng hạng mục `nút Start/Stop` nhưng là task `Viết unit test nút Start/Stop` thay vì `Triển khai code`. |
| **`0`** | `easy_neg` | **Mẫu âm dễ:** Task thuộc dự án khác và không liên quan tới nội dung ghi chú. | Note về `Timer Module` ghép với task thuộc dự án `Client Portal & CRM`. |

## 4. Quy tắc xử lý các ca đặc biệt
1. **Ca `no-match` (`is_no_match = 1`):**
   * Áp dụng khi ghi chú quá mơ hồ/thiếu thông tin, là việc hành chính chung ngoài hệ thống, hoặc đầu việc được nhắc tới không tồn tại trong `candidates.csv`.
   * **Bắt buộc:** Toàn bộ cặp sinh ra cho ngữ cảnh `no-match` đều có `label = 0` (gồm cả `hard_neg` cùng dự án và `easy_neg` khác dự án).
2. **Ca `cold-start` (`is_cold_start = 1`):**
   * Đánh dấu các ngữ cảnh ở `val` hoặc `test` có `user_id` chưa từng xuất hiện trong `train`, hoặc có task đúng (`label = 1`) chưa từng xuất hiện làm nhãn dương trong `train`.
   * Không được loại bỏ các ca này; giữ nguyên trong `val`/`test` để đo khả năng tổng quát hóa ở Sprint 3–4 (`T18`, `T19`, `T26`).
3. **Task trùng tên / khác quyền:**
   * Nếu hai task có tên giống nhau nhưng thuộc hai dự án khác nhau hoặc người dùng không nằm trong `allowed_users`, chỉ task đúng dự án và đúng quyền mới được gán nhãn `1`; task còn lại là `hard_neg` (`label = 0`).

## 5. Quy tắc chia tập (`split`) và chống rò rỉ dữ liệu
* **Chia theo thời gian:** Mọi bản ghi trong `train` có `created_at` nhỏ hơn `val`, và `val` nhỏ hơn `test`.
* **Chia theo nhóm nguồn (`source_group`):** Các ngữ cảnh cùng một `source_group` phải nằm trọn trong cùng một tập (`train`, `val` hoặc `test`).
* **Chống rò rỉ văn bản:** Không tồn tại hai `note_text` trùng lặp (sau chuẩn hóa chữ thường và khoảng trắng) nằm ở hai tập khác nhau.
* **Khóa tập `test`:** Sau khi chốt G1, không dùng `test` để chọn đặc trưng hay tinh chỉnh ngưỡng; chỉ dùng khi đánh giá sau khi khóa baseline ở `T18`.

## 6. Quy trình kiểm tra chéo & chốt nhãn
1. Kiểm tra tự động bằng lệnh `python check_dataset.py` (100% tiêu chí phải `PASS`).
2. Lấy mẫu ngẫu nhiên tối thiểu 20–30 ngữ cảnh (gồm ca thường, `hard_neg`, `no-match`) nhờ thành viên thứ hai/Leader kiểm tra chéo và thống nhất các ca tranh chấp.
3. Chạy `python build_manifest_and_checksum.py` để khóa `checksums.sha256` và `manifest.json` trước khi tạo PR nghiệm thu `T12`.
