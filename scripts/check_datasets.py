from __future__ import annotations

import json
from pathlib import Path


def is_lfs_pointer(path: Path) -> bool:
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return False
    return text.startswith("version https://git-lfs.github.com/spec/v1")


def main() -> int:
    issues: list[str] = []
    info: list[str] = []
    warnings: list[str] = []

    raw_root = Path("data/open/raw")
    if not raw_root.exists():
        issues.append("missing data/open/raw")
    else:
        info.append(f"raw_root_exists: {raw_root}")

    screenspot_data = Path("data/open/raw/screenspot/data")
    if screenspot_data.exists():
        parquet_files = sorted(screenspot_data.glob("*.parquet"))
        info.append(f"screenspot_parquet_files: {len(parquet_files)}")
        lfs_count = sum(1 for p in parquet_files if is_lfs_pointer(p))
        if lfs_count:
            issues.append(
                f"screenspot_has_lfs_pointers: {lfs_count}/{len(parquet_files)} files are LFS pointers (run git lfs pull)"
            )
    else:
        issues.append("missing data/open/raw/screenspot/data")

    google_repo = Path("data/open/raw/google-research")
    if google_repo.exists():
        aitw_dir = google_repo / "android_in_the_wild"
        if not aitw_dir.exists():
            warnings.append(
                "google_research_missing_android_in_the_wild_subdir (optional on Windows one-click flow)"
            )
        sparse_file = google_repo / ".git" / "info" / "sparse-checkout"
        if sparse_file.exists():
            content = sparse_file.read_text(encoding="utf-8", errors="ignore")
            if "android_in_the_wild" not in content:
                warnings.append(
                    "google_research_sparse_checkout_not_scoped_to_android_in_the_wild"
                )
        else:
            warnings.append(
                "google_research_not_sparse_checkout (recommended to reduce Windows path issues)"
            )

    sft_sample = Path("android_gui_agent/data/sft/sample_data.jsonl")
    if sft_sample.exists():
        rows = 0
        with sft_sample.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                rows += 1
                rec = json.loads(line)
                for img in rec.get("images", []):
                    if not Path(img).exists():
                        issues.append(f"sample_data_missing_image: {img}")
        info.append(f"sample_data_rows: {rows}")
        if rows < 10:
            issues.append(f"sample_data_too_small: {rows} rows (<10)")
    else:
        issues.append("missing android_gui_agent/data/sft/sample_data.jsonl")

    for line in info:
        print(f"[INFO] {line}")
    for w in warnings:
        print(f"[WARN] {w}")
    if issues:
        for issue in issues:
            print(f"[ISSUE] {issue}")
        return 1

    print("[OK] dataset health checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
