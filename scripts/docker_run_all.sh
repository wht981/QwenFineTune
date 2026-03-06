#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT_DIR"

DOWNLOAD_DATASETS="${DOWNLOAD_DATASETS:-1}"
PREPARE_DATA="${PREPARE_DATA:-1}"
RUN_TRAIN="${RUN_TRAIN:-1}"
MAX_SAMPLES="${MAX_SAMPLES:-1000}"
SPLIT_SEED="${SPLIT_SEED:-42}"
MAX_VALIDATE_RECORDS="${MAX_VALIDATE_RECORDS:-200}"
TRAIN_MAX_STEPS="${TRAIN_MAX_STEPS:-50}"
DATASET_LIMIT="${DATASET_LIMIT:-200}"
TRAIN_CONFIG="${TRAIN_CONFIG:-android_gui_agent/configs/train_24gb.yaml}"

echo "[PIPELINE] start in $ROOT_DIR"

if [ "$DOWNLOAD_DATASETS" = "1" ]; then
  echo "[PIPELINE] download datasets"
  bash scripts/download_datasets.sh
fi

if [ "$PREPARE_DATA" = "1" ]; then
  echo "[PIPELINE] prepare open data"
  python scripts/prepare_open_data_fast.py \
    --input data/open/raw/screenspot/data \
    --image-root data/open/raw/screenspot \
    --output data/open/converted/screenspot_train.jsonl \
    --max-samples "$MAX_SAMPLES"

  echo "[PIPELINE] split dataset"
  python scripts/split_dataset.py \
    --input data/open/converted/screenspot_train.jsonl \
    --output-dir data/open/splits \
    --seed "$SPLIT_SEED" \
    --train 80 --val 10 --test 10

  echo "[PIPELINE] validate train split"
  python -m android_gui_agent.dataset.validator \
    --input data/open/splits/train.jsonl \
    --check-images \
    --max-records "$MAX_VALIDATE_RECORDS"
fi

if [ "$RUN_TRAIN" = "1" ]; then
  echo "[PIPELINE] run training"
  TRAIN_ARGS=()
  if [ -n "${WANDB_API_KEY:-}" ]; then
    TRAIN_ARGS+=(--report-to wandb)
    if [ -n "${WANDB_RUN_NAME:-}" ]; then
      TRAIN_ARGS+=(--run-name "$WANDB_RUN_NAME")
    fi
    if [ -n "${WANDB_PROJECT:-}" ]; then
      TRAIN_ARGS+=(--wandb-project "$WANDB_PROJECT")
    fi
  fi

  python -m android_gui_agent.training.train \
    --config "$TRAIN_CONFIG" \
    --data data/open/splits/train.jsonl \
    --max_steps "$TRAIN_MAX_STEPS" \
    --dataset-limit "$DATASET_LIMIT" \
    "${TRAIN_ARGS[@]}"
fi

echo "[PIPELINE] done"
