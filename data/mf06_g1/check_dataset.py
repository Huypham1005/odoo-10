#!/usr/bin/env python3
"""
Script kiểm tra tự động nghiệm thu Task T12 (MF06 - Mốc G1).
Kiểm tra:
1. Định lượng sàn T06 (>=500 ngữ cảnh, >=2.000 ứng viên, >=5.000 cặp, >=100 ngữ cảnh test, >=30% mẫu âm khó)
2. Toàn vẹn khóa ngoại & không trùng cặp
3. Chia split theo thời gian và nhóm nguồn (không rò rỉ)
4. Rò rỉ văn bản giữa các tập
5. Ca cold-start (người dùng mới / task mới trong val & test)
6. Ca no-match (tồn tại ở val & test và không có nhãn 1)
7. Checksum SHA-256 và manifest.json
"""
import csv
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent


def load_csv(path: Path):
    with open(path, "r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def norm_text(s: str) -> str:
    return " ".join(s.lower().strip().split())


def main():
    errors = []

    def check(name: str, condition: bool, detail: str):
        status = "PASS" if condition else "FAIL"
        print(f"[{status}] {name}: {detail}")
        if not condition:
            errors.append(f"{name}: {detail}")

    print("=" * 72)
    print("BÁO CÁO KIỂM TRA DỮ LIỆU T12 - MF06 (G1)")
    print("=" * 72)

    contexts = load_csv(DATA_DIR / "contexts.csv")
    candidates = load_csv(DATA_DIR / "candidates.csv")
    pairs = load_csv(DATA_DIR / "pairs.csv")
    splits = load_csv(DATA_DIR / "splits.csv")

    ctx_map = {r["context_id"]: r for r in contexts}
    cand_map = {r["task_id"]: r for r in candidates}
    split_map = {r["context_id"]: r["split"] for r in splits}

    # 1. Threshold checks (T06 floor)
    print("\n--- 1. KIỂM TRA ĐỊNH LƯỢNG SÀN T06 ---")
    n_ctx = len(contexts)
    n_cand = len(candidates)
    n_pairs = len(pairs)
    split_counts = Counter(split_map.values())
    n_test = split_counts.get("test", 0)

    hard_neg = sum(1 for r in pairs if r["neg_type"] == "hard_neg" and r["label"] == "0")
    total_neg = sum(1 for r in pairs if r["label"] == "0")
    hard_ratio_neg = (hard_neg / total_neg) if total_neg else 0.0
    hard_ratio_all = (hard_neg / n_pairs) if n_pairs else 0.0

    check("Số ngữ cảnh (>= 500)", n_ctx >= 500, f"{n_ctx}")
    check("Số ứng viên (>= 2.000)", n_cand >= 2000, f"{n_cand}")
    check("Số cặp context-candidate (>= 5.000)", n_pairs >= 5000, f"{n_pairs}")
    check("Số ngữ cảnh test (>= 100)", n_test >= 100, f"train={split_counts['train']}, val={split_counts['val']}, test={n_test}")
    check(
        "Tỷ lệ mẫu âm khó (>= 30%)",
        hard_ratio_neg >= 0.30 and hard_ratio_all >= 0.30,
        f"{hard_neg}/{total_neg} mẫu âm ({hard_ratio_neg*100:.1f}%) | {hard_neg}/{n_pairs} tổng cặp ({hard_ratio_all*100:.1f}%)"
    )

    # 2. Referential integrity & duplicates
    print("\n--- 2. KIỂM TRA TOÀN VẸN DỮ LIỆU ---")
    missing_ctx_in_splits = set(ctx_map.keys()) ^ set(split_map.keys())
    check("Khớp 1-1 contexts.csv và splits.csv", len(missing_ctx_in_splits) == 0, f"lệch={len(missing_ctx_in_splits)}")

    bad_pair_refs = sum(1 for r in pairs if r["context_id"] not in ctx_map or r["task_id"] not in cand_map)
    check("Khóa ngoại trong pairs.csv hợp lệ", bad_pair_refs == 0, f"lỗi tham chiếu={bad_pair_refs}")

    pair_keys = [(r["context_id"], r["task_id"]) for r in pairs]
    dup_pairs = len(pair_keys) - len(set(pair_keys))
    check("Không trùng cặp (context_id, task_id)", dup_pairs == 0, f"trùng={dup_pairs}")

    # 3. Chronological split & source_group leakage
    print("\n--- 3. KIỂM TRA SPLIT THEO THỜI GIAN, NHÓM NGUỒN & RÒ RỈ ---")
    by_split = defaultdict(list)
    for r in contexts:
        by_split[split_map[r["context_id"]]].append(r)

    max_train_dt = max(r["created_at"] for r in by_split["train"])
    min_val_dt = min(r["created_at"] for r in by_split["val"])
    max_val_dt = max(r["created_at"] for r in by_split["val"])
    min_test_dt = min(r["created_at"] for r in by_split["test"])

    check(
        "Thứ tự thời gian train < val < test",
        max_train_dt < min_val_dt and max_val_dt < min_test_dt,
        f"train_max={max_train_dt} < val=[{min_val_dt}..{max_val_dt}] < test_min={min_test_dt}"
    )

    sg_train = {r["source_group"] for r in by_split["train"]}
    sg_val = {r["source_group"] for r in by_split["val"]}
    sg_test = {r["source_group"] for r in by_split["test"]}
    sg_overlap = (sg_train & sg_val) | (sg_train & sg_test) | (sg_val & sg_test)
    check("Không chồng lấn source_group giữa các tập", len(sg_overlap) == 0, f"số nhóm trùng={len(sg_overlap)}")

    txt_train = {norm_text(r["note_text"]) for r in by_split["train"]}
    txt_val = {norm_text(r["note_text"]) for r in by_split["val"]}
    txt_test = {norm_text(r["note_text"]) for r in by_split["test"]}
    txt_overlap = (txt_train & txt_val) | (txt_train & txt_test) | (txt_val & txt_test)
    check("Không rò rỉ note_text trùng nhau giữa các tập", len(txt_overlap) == 0, f"số câu trùng={len(txt_overlap)}")

    # 4. Cold-start check
    print("\n--- 4. KIỂM TRA CA COLD-START ---")
    train_users = {r["user_id"] for r in by_split["train"]}
    pos_task_by_ctx = defaultdict(list)
    for r in pairs:
        if r["label"] == "1":
            pos_task_by_ctx[r["context_id"]].append(r["task_id"])

    train_pos_tasks = set()
    for r in by_split["train"]:
        train_pos_tasks.update(pos_task_by_ctx[r["context_id"]])

    val_cold_users = {r["user_id"] for r in by_split["val"] if r["user_id"] not in train_users}
    test_cold_users = {r["user_id"] for r in by_split["test"] if r["user_id"] not in train_users}

    val_cold_tasks = {t for r in by_split["val"] for t in pos_task_by_ctx[r["context_id"]] if t not in train_pos_tasks}
    test_cold_tasks = {t for r in by_split["test"] for t in pos_task_by_ctx[r["context_id"]] if t not in train_pos_tasks}

    check(
        "Tồn tại user/task cold-start ở tập val",
        len(val_cold_users) > 0 and len(val_cold_tasks) > 0,
        f"unseen_users={len(val_cold_users)}, unseen_pos_tasks={len(val_cold_tasks)}"
    )
    check(
        "Tồn tại user/task cold-start ở tập test",
        len(test_cold_users) > 0 and len(test_cold_tasks) > 0,
        f"unseen_users={len(test_cold_users)}, unseen_pos_tasks={len(test_cold_tasks)}"
    )

    # 5. No-match check
    print("\n--- 5. KIỂM TRA CA NO-MATCH ---")
    nm_train = [r for r in by_split["train"] if r["is_no_match"] == "1"]
    nm_val = [r for r in by_split["val"] if r["is_no_match"] == "1"]
    nm_test = [r for r in by_split["test"] if r["is_no_match"] == "1"]

    nm_with_pos = [
        r["context_id"] for r in contexts
        if r["is_no_match"] == "1" and len(pos_task_by_ctx[r["context_id"]]) > 0
    ]
    normal_without_pos = [
        r["context_id"] for r in contexts
        if r["is_no_match"] == "0" and len(pos_task_by_ctx[r["context_id"]]) == 0
    ]

    check(
        "Có đầy đủ ca no-match trong train/val/test",
        len(nm_train) > 0 and len(nm_val) > 0 and len(nm_test) > 0,
        f"train={len(nm_train)}, val={len(nm_val)}, test={len(nm_test)}"
    )
    check("Ca no-match không có cặp nhãn 1", len(nm_with_pos) == 0, f"vi phạm={len(nm_with_pos)}")
    check("Ca thường đều có ít nhất 1 cặp nhãn 1", len(normal_without_pos) == 0, f"vi phạm={len(normal_without_pos)}")

    # 6. Checksum & Manifest verification
    print("\n--- 6. KIỂM TRA CHECKSUM & MANIFEST ---")
    checksum_path = DATA_DIR / "checksums.sha256"
    manifest_path = DATA_DIR / "manifest.json"
    check("Tồn tại checksums.sha256 và manifest.json", checksum_path.exists() and manifest_path.exists(), "OK")

    if checksum_path.exists():
        mismatches = []
        for line in checksum_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            expected_hash, fname = line.strip().split(None, 1)
            actual_hash = sha256_file(DATA_DIR / fname)
            if expected_hash != actual_hash:
                mismatches.append(fname)
        check("Toàn bộ SHA-256 checksum khớp file CSV", len(mismatches) == 0, f"lệch={len(mismatches)}")

    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        m_counts = manifest.get("counts", {})
        counts_ok = (
            m_counts.get("contexts") == n_ctx
            and m_counts.get("candidates") == n_cand
            and m_counts.get("pairs") == n_pairs
        )
        check("Thống kê trong manifest.json khớp dữ liệu thực tế", counts_ok, f"manifest={m_counts.get('contexts')}/{m_counts.get('candidates')}/{m_counts.get('pairs')}")

    print("\n" + "=" * 72)
    if errors:
        print(f"KẾT LUẬN: KHÔNG ĐẠT ({len(errors)} lỗi)")
        for e in errors:
            print(f"  - {e}")
        sys.exit(1)
    else:
        print("KẾT LUẬN: ĐẠT TOÀN BỘ TIÊU CHÍ NGHIỆM THU T12 (G1)")
        sys.exit(0)


if __name__ == "__main__":
    main()
