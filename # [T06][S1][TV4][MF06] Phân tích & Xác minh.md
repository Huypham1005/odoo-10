# [T06][S1][TV4][MF06] Phân tích & Xác minh nguồn dữ liệu AI gợi ý Task

- **Người thực hiện:** TV4
- **Sprint:** Sprint 1
- **Phân hệ:** MF06 – AI gợi ý Task cho Timesheet trên Odoo 19
- **Mục tiêu:** Xác minh nguồn dữ liệu, thiết kế cấu trúc Input/Output, schema CSV, dữ liệu mẫu và đề xuất mô hình/phương pháp đánh giá trước mốc chốt phạm vi **G0**.

---

## 1. Phân tích Input và Output

Bài toán **MF06** là bài toán **Xếp hạng ứng viên (Candidate Ranking / Recommendation)** nhằm gợi ý **Top 3 task** phù hợp nhất khi nhân viên nhập dòng Timesheet nháp trên Odoo.

### 1.1. Input (Đầu vào)
Hệ thống nhận vào 2 nhóm thông tin: **Ngữ cảnh nhập liệu (Context)** và **Danh sách Task ứng viên (Candidates)** đã được lọc theo quyền truy cập của nhân viên trên Odoo.

| Nhóm | Trường dữ liệu | Kiểu dữ liệu | Mô tả |
| :--- | :--- | :--- | :--- |
| **Context** | `user_id` | Integer | ID nhân viên đang nhập timesheet |
| **Context** | `company_id` | Integer | ID công ty (đảm bảo cô lập dữ liệu đa công ty) |
| **Context** | `work_date` | Date (`YYYY-MM-DD`) | Ngày thực hiện công việc |
| **Context** | `note_text` | String | Ghi chú công việc nhân viên gõ vào form nháp |
| **Context** | `recent_task_ids` | List[Int] | Danh sách các task nhân viên vừa ghi giờ trong 7–14 ngày gần nhất |
| **Candidate** | `task_id` | Integer | ID của task ứng viên (chỉ lấy task thuộc dự án nhân viên có quyền) |
| **Candidate** | `project_id` | Integer | ID dự án chứa task |
| **Candidate** | `task_name` | String | Tiêu đề task |
| **Candidate** | `task_description` | String | Mô tả chi tiết của task |
| **Candidate** | `assignee_ids` | List[Int] | Danh sách nhân viên được phân công vào task |
| **Candidate** | `stage_name` | String | Trạng thái hiện tại (In Progress, Review, Done...) |
| **Candidate** | `last_updated` | Datetime | Thời điểm cập nhật gần nhất của task |

### 1.2. Output (Đầu ra)
Hệ thống trả về danh sách tối đa **Top 3 task** có điểm phù hợp cao nhất kèm trạng thái tin cậy, **không tự động ghi giờ** và **chỉ điền task/dự án được phép**:

```json
{
  "status": "ok", // "ok" | "no_match" (khi điểm dưới ngưỡng hoặc khoảng cách điểm quá sát)
  "suggestions": [
    {
      "rank": 1,
      "project_id": 12,
      "task_id": 105,
      "score": 0.89,
      "source_reason": "Khớp từ khóa mô tả & được phân công trực tiếp"
    },
    {
      "rank": 2,
      "project_id": 12,
      "task_id": 108,
      "score": 0.71,
      "source_reason": "Cùng dự án & vừa ghi giờ gần đây"
    },
    {
      "rank": 3,
      "project_id": 15,
      "task_id": 204,
      "score": 0.54,
      "source_reason": "Tương đồng ngữ nghĩa với ghi chú"
    }
  ]
}
```

- **Cơ chế từ chối (`no_match` / Abstain):** Nếu điểm cao nhất `< threshold` hoặc chênh lệch giữa Top 1 và Top 2 quá sát (không đủ căn cứ phân biệt), hệ thống trả về `no_match` để tránh gợi ý sai.

---

## 2. Khảo sát nguồn Dataset & Kế hoạch dữ liệu (Nghiệm thu T06)

### 2.1. Nguồn dữ liệu và Quyền sử dụng
Do dữ liệu Timesheet thực tế của doanh nghiệp mang tính bảo mật, nhóm sử dụng kết hợp **2 nguồn dữ liệu hợp pháp**:

1. **Nguồn 1 – Dữ liệu Issue/Task mã nguồn mở (Public Repositories):**
   - **Nguồn:** GitHub Issues / Jira Public Projects (ví dụ: Apache Jira, Odoo Community issues).
   - **Quyền sử dụng:** Giấy phép mở (Apache 2.0 / MIT / CC-BY 4.0), được phép sử dụng cho mục đích nghiên cứu, học thuật và huấn luyện mô hình nội bộ. Không chứa thông tin định danh cá nhân (PII).
2. **Nguồn 2 – Dữ liệu mô phỏng nghiệp vụ Odoo (Synthetic & Domain-specific):**
   - **Nguồn:** Tự xây dựng kịch bản dự án phần mềm/dịch vụ (ERP, Web, Mobile, Bảo trì) bằng tiếng Việt & tiếng Anh sát với môi trường Odoo 19.
   - **Quyền sử dụng:** Do nhóm tự tạo 100%, toàn quyền sở hữu và công bố trong kho mã nguồn bài tập.

### 2.2. Định nghĩa nhãn & Mẫu âm khó (Hard Negatives)
Mỗi dòng dữ liệu là một cặp `(context_id, candidate_task_id)`:
- **Nhãn `1` (Positive):** Task thực tế mà nhân viên đã chọn để ghi giờ cho ngữ cảnh đó.
- **Nhãn `0` (Negative):** Task không được chọn, chia làm 2 loại:
  - **Mẫu âm dễ (Easy Negative):** Task thuộc dự án khác, nội dung không liên quan.
  - **Mẫu âm khó (Hard Negative – yêu cầu ≥ 30%):** Task **cùng dự án**, **trùng từ khóa một phần** (ví dụ: cùng có chữ "API", "fix bug", "Odoo"), hoặc **cùng người phụ trách** nhưng không phải task đúng của ghi chú đó.

### 2.3. Kế hoạch đạt chỉ tiêu số lượng (Cho mốc G1 – T12)

| Chỉ tiêu bắt buộc (T06) | Mục tiêu | Nguồn 1 (Public) | Nguồn 2 (Tự sinh/Odoo) | Ghi chú |
| :--- | :---: | :---: | :---: | :--- |
| Số ngữ cảnh (Contexts) | **≥ 500** | 300 | 200 | Chia theo thời gian & nhóm nguồn |
| Số ứng viên (Candidates) | **≥ 2.000** | 1.200 | 800 | Bao gồm task trùng tên/cùng dự án |
| Số cặp `(context, candidate)` | **≥ 5.000** | 3.000 | 2.000 | Trung bình 10 ứng viên/ngữ cảnh |
| Ngữ cảnh tập Test | **≥ 100** | 60 | 40 | Tách biệt hoàn toàn, chống rò rỉ |
| Tỷ lệ mẫu âm khó | **≥ 30%** | ≥ 35% | ≥ 35% | Chọn qua BM25 top-k sai + cùng dự án |

### 2.4. Báo cáo thiếu hụt & Rủi ro trước G0 (Gửi Leader – TV1)
- **Tình trạng hiện tại:** Đã chốt schema và dữ liệu mẫu thử nghiệm; chưa thu thập đủ 500 ngữ cảnh và 5.000 cặp ở Sprint 1.
- **Rủi ro thiếu hụt:** Dữ liệu tiếng Việt tự nhiên cho ghi chú Timesheet ngắn (3–10 từ, viết tắt) ít có sẵn trên các nguồn public.
- **Phương án xử lý:** Sang đầu Sprint 2 (T12), dùng script kết hợp chuẩn hóa dữ liệu từ GitHub/Jira + sinh thêm kịch bản tiếng Việt có kiểm duyệt chéo (TV4 & TV1) để đảm bảo đủ sàn số lượng và không bị rò rỉ dữ liệu (data leakage) giữa Train/Val/Test.

---

## 3. Thiết kế CSV và Dữ liệu mẫu

Để thuận tiện quản lý, tính checksum và tách tập Train/Val/Test ở Sprint 2 (T12), dữ liệu được lưu dưới dạng bảng phẳng (CSV, mã hóa UTF-8):

### 3.1. Cấu trúc cột (Schema CSV)
- `pair_id`: Mã định danh duy nhất của cặp.
- `context_id`: Mã ngữ cảnh nhập timesheet.
- `source_group`: Nhóm nguồn (`github_public`, `odoo_synthetic`) – dùng để kiểm tra rò rỉ và phân nhóm đánh giá.
- `timestamp`: Thời điểm phát sinh (`YYYY-MM-DD HH:MM:SS`) – dùng để split theo thời gian.
- `user_id`: ID nhân viên.
- `note_text`: Nội dung ghi chú nhân viên nhập.
- `candidate_task_id`: ID task ứng viên.
- `project_id`: ID dự án.
- `task_name`: Tiêu đề task ứng viên.
- `is_assigned`: `1` nếu nhân viên được phân công task này, `0` nếu không.
- `is_recent_task`: `1` nếu nhân viên có log giờ vào task này trong 7 ngày qua, `0` nếu không.
- `label`: `1` (đúng task) hoặc `0` (sai task).
- `negative_type`: `none` (nếu label=1), `hard` (mẫu âm khó), `easy` (mẫu âm dễ).

### 3.2. Dữ liệu mẫu (Sample CSV)

```csv
pair_id,context_id,source_group,timestamp,user_id,note_text,candidate_task_id,project_id,task_name,is_assigned,is_recent_task,label,negative_type
P001,C001,odoo_synthetic,2026-03-01 09:30:00,4,Sua loi khong luu duoc timer khi f5 trang,101,10,Xay dung chuc nang Start/Stop timer tren Odoo,1,1,1,none
P002,C001,odoo_synthetic,2026-03-01 09:30:00,4,Sua loi khong luu duoc timer khi f5 trang,102,10,Kiem thu timer qua ngay va mat ket noi,1,0,0,hard
P003,C001,odoo_synthetic,2026-03-01 09:30:00,4,Sua loi khong luu duoc timer khi f5 trang,205,12,Tao bao cao doi soat hoa don theo ky,0,0,0,easy
P004,C002,odoo_synthetic,2026-03-02 14:15:00,5,Viet API loc gio da duyet cho ben hoa don,201,12,Loc gio tinh phi va chong ban giao trung,1,1,1,none
P005,C002,odoo_synthetic,2026-03-02 14:15:00,5,Viet API loc gio da duyet cho ben hoa don,202,12,Doi soat dieu chinh gio sau xuat hoa don,1,0,0,hard
```

---

## 4. Đề xuất Mô hình và Phương pháp Đánh giá

### 4.1. Các Baseline (Mốc so sánh – T18)
Trước khi huấn luyện mô hình học máy, hệ thống sẽ khóa 2 baseline đơn giản trên cùng tập ứng viên và cùng cách chia dữ liệu:
1. **Baseline 1 – Task gần nhất (Recency Heuristic):** Xếp hạng ưu tiên các task mà nhân viên vừa ghi giờ gần đây nhất.
2. **Baseline 2 – BM25 (Lexical Matching):** Tính điểm tương đồng từ khóa giữa `note_text` và `task_name + task_description`.

### 4.2. Mô hình đề xuất (Ranking Model – T19)
Đề xuất kiến trúc **Learning-to-Rank nhẹ (LightGBM / XGBoost Ranker)** kết hợp đặc trưng văn bản và đặc trưng nghiệp vụ Odoo:
- **Đặc trưng văn bản (Text Features):** Điểm BM25, TF-IDF Cosine Similarity, hoặc độ tương đồng vector từ mô hình embedding đa ngôn ngữ nhẹ (như `paraphrase-multilingual-MiniLM-L12-v2`).
- **Đặc trưng nghiệp vụ (Domain Features):** `is_assigned`, `is_recent_task`, tần suất log giờ của user vào project đó, độ mới của task (`days_since_last_updated`).
- **Ưu điểm:** Chạy nhanh trên CPU nội bộ (phù hợp triển khai dịch vụ AI nội bộ tích hợp vào Odoo ở Sprint 4), dễ giải thích lý do gợi ý (`source_reason`) và dễ tinh chỉnh ngưỡng `no_match`.

### 4.3. Phương pháp & Chỉ số đánh giá (G2 – T26)
- **Chiến lược chia tập:** Chia theo **thời gian (Time-based split)** và kiểm tra tách biệt **nhóm nguồn**, bổ sung kiểm thử **cold-start** (nhân viên/task mới) và **no-match** (ghi chú không khớp task nào).
- **Chỉ số mục tiêu (Ngưỡng nghiệm thu G2):**
  - **NDCG@5 ≥ 0.65** (đo chất lượng thứ hạng trong Top 5).
  - **Recall@5 ≥ 0.80** (tỷ lệ task đúng xuất hiện trong Top 5).
  - **MRR (Mean Reciprocal Rank):** Báo cáo bổ sung để đánh giá độ chính xác của vị trí Top 1–3.
  - **No-match Precision / Recall:** Đánh giá khả năng từ chối gợi ý khi không đủ căn cứ.
- **Kiểm chứng nâng cao:** Thực hiện ít nhất **2 thí nghiệm Ablation** (ví dụ: bỏ đặc trưng `is_recent_task`, bỏ đặc trưng text), tính khoảng tin cậy (CI) và phân tích tối thiểu **20 ca lỗi**.

---

## 5. Xác nhận Nghiệm thu (Điền khi review)
- **Người kiểm tra (Reviewer):** `[Tên TV1 / Leader]`
- **Kết quả:** `[Chờ duyệt / Đạt / Cần bổ sung]`
- **Link Pull Request:** `[Dán link PR GitHub]`