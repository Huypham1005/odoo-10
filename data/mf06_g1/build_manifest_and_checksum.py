#!/usr/bin/env python3
"""
Tạo checksums.sha256 và manifest.json cho tập dữ liệu MF06 - Mốc G1 (Task T12).
Chạy lại script này bất cứ khi nào bạn thay thế các file CSV bằng dữ liệu mới từ T06.
"""
import csv
import hashlib
import json
from collections import Counter
from datetime import datetime
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent
CSV_FILES = ["contexts.csv", "candidates.csv", "pairs.csv", "splits.csv"]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_csv(path: Path):
    with open(path, "r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def main():
    # 1. Generate checksums.sha256
    checksums = {}
    lines = []
    for fname in CSV_FILES:
        fpath = DATA_DIR / fname
        digest = sha256_file(fpath)
        checksums[fname] = digest
        lines.append(f"{digest}  {fname}")

    (DATA_DIR / "checksums.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # 2. Compute exact stats from CSVs
    contexts = load_csv(DATA_DIR / "contexts.csv")
    candidates = load_csv(DATA_DIR / "candidates.csv")
    pairs = load_csv(DATA_DIR / "pairs.csv")
    splits = load_csv(DATA_DIR / "splits.csv")

    split_map = {r["context_id"]: r["split"] for r in splits}
    split_counts = Counter(split_map.values())

    pos_count = sum(1 for r in pairs if r["label"] == "1")
    hard_neg_count = sum(1 for r in pairs if r["neg_type"] == "hard_neg")
    easy_neg_count = sum(1 for r in pairs if r["neg_type"] == "easy_neg")
    total_neg = hard_neg_count + easy_neg_count

    nomatch_by_split = Counter(
        split_map[r["context_id"]] for r in contexts if r["is_no_match"] == "1"
    )
    cold_by_split = Counter(
        split_map[r["context_id"]] for r in contexts if r["is_cold_start"] == "1"
    )

    time_ranges = {}
    for sp in ("train", "val", "test"):
        dts = sorted(r["created_at"] for r in contexts if split_map.get(r["context_id"]) == sp)
        time_ranges[sp] = {"min": dts[0] if dts else None, "max": dts[-1] if dts else None}

    manifest = {
        "task_id": "T12",
        "module": "MF06",
        "milestone": "G1",
        "dataset_name": "mf06_task_ranking_g1",
        "version": "G1-v1.0",
        "owner": "TV4",
        "created_at": datetime.now().strftime("%Y-%m-%d"),
        "source_and_license": "[Dữ liệu tổng hợp mô phỏng nghiệp vụ Odoo 19 theo phương án đã duyệt ở G0, dùng nội bộ đồ án.] Ghi rõ nguồn dữ liệu đã được Leader duyệt ở G0 (ví dụ: dữ liệu tổng hợp / trích xuất Odoo 19 thử nghiệm) và quyền sử dụng nội bộ đồ án.",
        "reviewer": {
            "name": "[Điền tên người kiểm tra, vd: TV1 - nhật hải}",
            "status": "PENDING_REVIEW"
        },
        "counts": {
            "contexts": len(contexts),
            "candidates": len(candidates),
            "pairs": len(pairs),
            "positive_pairs": pos_count,
            "negative_pairs": total_neg,
            "hard_negative_pairs": hard_neg_count,
            "easy_negative_pairs": easy_neg_count,
            "hard_negative_ratio_of_negatives": round(hard_neg_count / total_neg, 4) if total_neg else 0.0,
            "hard_negative_ratio_of_all_pairs": round(hard_neg_count / len(pairs), 4) if pairs else 0.0,
            "no_match_contexts_total": sum(nomatch_by_split.values()),
            "no_match_by_split": dict(nomatch_by_split),
            "cold_start_contexts_total": sum(cold_by_split.values()),
            "cold_start_by_split": dict(cold_by_split)
        },
        "split_strategy": {
            "method": "chronological_and_source_group_disjoint",
            "counts": {
                "train": split_counts.get("train", 0),
                "val": split_counts.get("val", 0),
                "test": split_counts.get("test", 0)
            },
            "time_ranges": time_ranges,
            "test_lock_policy": "Khóa tập test trong toàn bộ bước tinh chỉnh baseline/model ở T18-T19; chỉ mở để chấm cuối cùng theo chuẩn G2."
        },
        "files": {
            fname: {"sha256": checksums[fname]} for fname in CSV_FILES
        },
        "supporting_docs": [
            "labeling_guide.md",
            "checksums.sha256",
            "check_dataset.py",
            "validation_report.txt"
        ]
    }

    (DATA_DIR / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print("Đã tạo thành công checksums.sha256 và manifest.json.")


if __name__ == "__main__":
    main()
