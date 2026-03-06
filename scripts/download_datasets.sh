#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
RAW_DIR="$ROOT_DIR/data/open/raw"
META_DIR="$ROOT_DIR/data/open/meta"
SCREENSHOT_DATASET_DIR="$RAW_DIR/screenspot"
GOOGLE_RESEARCH_DIR="$RAW_DIR/google-research"
AITW_SUBDIR="android_in_the_wild"

mkdir -p "$RAW_DIR" "$META_DIR"

echo "[INFO] Download target: $RAW_DIR"

if ! command -v git >/dev/null 2>&1; then
  echo "[ERROR] git is required but not found in PATH"
  exit 1
fi

export GIT_TERMINAL_PROMPT=0

clone_with_fallback() {
  local target_dir="$1"
  shift
  local urls=("$@")
  local max_attempts=3

  if [ -d "$target_dir/.git" ]; then
    echo "[INFO] Updating existing repo: $target_dir"
    git -C "$target_dir" pull --ff-only
    return 0
  fi

  for url in "${urls[@]}"; do
    local attempt
    for attempt in $(seq 1 "$max_attempts"); do
      echo "[INFO] Trying clone (${attempt}/${max_attempts}): $url"
      rm -rf "$target_dir"
      if git clone --depth 1 "$url" "$target_dir"; then
        return 0
      fi
      sleep 2
    done
  done

  echo "[ERROR] All fallback sources failed for $target_dir"
  return 1
}

ensure_screenspot_lfs() {
  local dir="$1"

  if [ ! -d "$dir/.git" ]; then
    echo "[ERROR] ScreenSpot repo not found at $dir"
    return 1
  fi

  if git lfs version >/dev/null 2>&1; then
    echo "[INFO] Running git lfs pull for ScreenSpot"
    git -C "$dir" lfs pull
  elif command -v git-lfs >/dev/null 2>&1; then
    echo "[INFO] Running git-lfs pull for ScreenSpot"
    git -C "$dir" lfs pull
  else
    echo "[ERROR] Git LFS is unavailable in this bash environment."
    echo "[ERROR] If this is WSL, install in WSL and initialize:"
    echo "[ERROR]   sudo apt update && sudo apt install -y git-lfs && git lfs install"
    echo "[ERROR] Or run Windows-native downloader instead:"
    echo "[ERROR]   powershell -ExecutionPolicy Bypass -File scripts/download_datasets.ps1"
    return 1
  fi

  local pointer_count=0
  if [ -d "$dir/data" ]; then
    while IFS= read -r -d '' file; do
      if head -n 1 "$file" | grep -q "^version https://git-lfs.github.com/spec/v1"; then
        pointer_count=$((pointer_count + 1))
      fi
    done < <(find "$dir/data" -type f -name "*.parquet" -print0)
  fi

  if [ "$pointer_count" -gt 0 ]; then
    echo "[ERROR] ScreenSpot still has $pointer_count LFS pointer file(s)."
    echo "[ERROR] Run manually: git -C '$dir' lfs pull"
    return 1
  fi

  echo "[INFO] ScreenSpot LFS files verified"
}

clone_google_research_sparse() {
  local repo_url="https://github.com/google-research/google-research.git"
  local dir="$1"
  local subdir="$2"

  if [ -d "$dir/.git" ]; then
    echo "[INFO] Updating existing google-research repo"
    git -C "$dir" sparse-checkout init --cone || true
    git -C "$dir" sparse-checkout set "$subdir"
    git -C "$dir" pull --ff-only
    return 0
  fi

  echo "[INFO] Cloning google-research as sparse checkout ($subdir only)"
  rm -rf "$dir"
  git clone --depth 1 --filter=blob:none --sparse "$repo_url" "$dir"
  git -C "$dir" sparse-checkout set "$subdir"
}

clone_with_fallback "$SCREENSHOT_DATASET_DIR" \
  "https://huggingface.co/datasets/rootsautomation/ScreenSpot" \
  "https://github.com/likaixin2000/ScreenSpot-Pro-GUI-Grounding.git"

ensure_screenspot_lfs "$SCREENSHOT_DATASET_DIR"
clone_google_research_sparse "$GOOGLE_RESEARCH_DIR" "$AITW_SUBDIR"

cat > "$META_DIR/download_log.md" <<EOF
# Dataset Download Log

- Timestamp: $(date -u +"%Y-%m-%dT%H:%M:%SZ")
- ScreenSpot source dir: $SCREENSHOT_DATASET_DIR
- Google Research source dir: $GOOGLE_RESEARCH_DIR
- Google Research sparse subtree: $AITW_SUBDIR

Notes:
- Rico is not auto-downloaded here because upstream distribution may require manual steps.
- See docs/dataset_download_guide.md for Rico instructions and license checks.
EOF

echo "[INFO] Done."
echo "[INFO] Next: run python scripts/check_datasets.py"
