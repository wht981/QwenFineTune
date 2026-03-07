# Android GUI Agent Platform

Enterprise-grade bootstrap for a reproducible Android GUI Agent training pipeline on Linux and remote GPU environments (including Vast.ai).

## Executive Summary

This repository provides a production-oriented workflow to:

1. Download and validate open GUI datasets
2. Convert raw annotations to multimodal SFT JSONL
3. Split datasets deterministically (train/val/test)
4. Fine-tune Qwen-VL style models with ms-swift
5. Track experiments with Weights & Biases
6. Run the full pipeline via Docker in one command

The project emphasizes repeatability, traceability, and operational safety over ad-hoc experimentation.

## Scope

In scope:

- Linux-first execution model
- Open-data bootstrap and data quality checks
- SFT training orchestration (`ms-swift`)
- Docker/Vast.ai one-click training path
- Basic grounding evaluation and smoke checks

Out of scope (current stage):

- Full RL/online policy optimization
- Production API serving stack
- Multi-tenant scheduling and quota control

## Architecture

```text
Open Data -> Conversion -> Validation -> Split -> Training -> Evaluation -> Reports
             (JSONL)      (schema+sem)   (deterministic)   (swift)   (metrics)
```

Key design decisions:

- Deterministic artifacts (`ensure_ascii=True`, line-by-line JSONL)
- Explicit semantic validation of action payloads
- Dataset split reproducibility using hash + seed manifest
- Dockerized execution for environment parity

## Repository Structure

```text
android_gui_agent/
  data_collection/          # screenshot/record/annotate utilities
  dataset/                  # action space, schema validator, SFT builder
  environment/              # emulator and gRPC health checks
  evaluation/               # grounding metrics
  inference/                # inference stub
  training/                 # ms-swift command assembly
  configs/                  # training presets (12GB / 24GB)

scripts/
  download_datasets.sh      # Linux dataset bootstrap
  prepare_open_data_fast.py # parquet -> JSONL + image extraction
  split_dataset.py          # deterministic train/val/test split
  docker_run_all.sh         # one-shot pipeline inside container

docs/
  PROJECT_RUNBOOK.md        # full operational runbook
  dataset_download_guide.md # dataset acquisition + licensing notes
```

## Platform Requirements

Mandatory:

- Linux host (Ubuntu 22.04+ recommended)
- Python 3.11+
- Git + Git LFS

For GPU training:

- NVIDIA GPU + CUDA runtime
- Docker + NVIDIA Container Toolkit (for containerized flow)

## Installation

```bash
pip install -r requirements.txt
```

Optional conda flow:

```bash
conda env create -f environment.yml
conda activate android-gui-agent
```

## Quick Start (Linux)

### 1) Baseline health

```bash
python -m pytest -q
python scripts/check_datasets.py
python scripts/check_android_env.py --soft-fail
```

### 2) Download datasets

```bash
bash scripts/download_datasets.sh
python scripts/check_datasets.py
```

### 3) Prepare and validate training data

```bash
python scripts/prepare_open_data_fast.py \
  --input data/open/raw/screenspot/data \
  --image-root data/open/raw/screenspot \
  --output data/open/converted/screenspot_train.jsonl \
  --max-samples 1000

python scripts/split_dataset.py \
  --input data/open/converted/screenspot_train.jsonl \
  --output-dir data/open/splits \
  --seed 42 --train 80 --val 10 --test 10

python -m android_gui_agent.dataset.validator \
  --input data/open/splits/train.jsonl \
  --check-images --max-records 200
```

### 4) Training dry-run

```bash
python -m android_gui_agent.training.train \
  --config android_gui_agent/configs/train_24gb.yaml \
  --data data/open/splits/train.jsonl \
  --max_steps 1 \
  --dataset-limit 50 \
  --dry-run
```

## Experiment Tracking (W&B)

Use environment variables (recommended with local `.env` loading in shell):

```bash
export WANDB_API_KEY=your_key
export WANDB_PROJECT=android-gui-agent
export WANDB_RUN_NAME=exp-001
```

Run training with reporting:

```bash
python -m android_gui_agent.training.train \
  --config android_gui_agent/configs/train_24gb.yaml \
  --data data/open/splits/train.jsonl \
  --max_steps 200 \
  --dataset-limit 500 \
  --report-to wandb \
  --wandb-project android-gui-agent \
  --run-name exp-001
```

## Docker and Vast.ai Operations

### Build image

```bash
docker build -f Dockerfile.vast -t qwen-gui-agent:vast .
```

### One-command end-to-end execution

```bash
docker run --gpus all --rm -it \
  -e WANDB_API_KEY=$WANDB_API_KEY \
  -e WANDB_PROJECT=android-gui-agent \
  -e WANDB_RUN_NAME=vast-train \
  -e DOWNLOAD_DATASETS=1 \
  -e PREPARE_DATA=1 \
  -e RUN_TRAIN=1 \
  -e MAX_SAMPLES=1000 \
  -e TRAIN_MAX_STEPS=50 \
  -e DATASET_LIMIT=200 \
  -v $(pwd):/workspace/QwenFineTune \
  qwen-gui-agent:vast
```

### Compose option

```bash
WANDB_API_KEY=xxxxx docker compose -f docker-compose.vast.yml up --build
```

## Use Fine-Tuned Checkpoints

After LoRA training, use a generated checkpoint path such as
`output/train_24gb/checkpoint-200` with the inference CLI:

```bash
python -m android_gui_agent.inference.infer \
  --model Qwen/Qwen2.5-VL-3B-Instruct \
  --adapter output/train_24gb/checkpoint-200 \
  --image path/to/screenshot.png \
  --instruction "<your task instruction>" \
  --output reports/predicted_action.json
```

Run demo UI with real model inference (not dummy mode):

```bash
python -m android_gui_agent.demo.app \
  --no-dummy \
  --model Qwen/Qwen2.5-VL-3B-Instruct \
  --adapter output/train_24gb/checkpoint-200
```

If you only need a smoke check without model loading, keep dummy mode on:

```bash
python -m android_gui_agent.demo.app --dummy
```

Control Android emulator with a prompt (agent loop):

```bash
python -m android_gui_agent.inference.emulator_agent \
  --prompt "Open Settings and scroll down" \
  --model Qwen/Qwen2.5-VL-3B-Instruct \
  --adapter output/train_24gb/checkpoint-200 \
  --max-steps 8
```

The loop runs: screenshot -> infer action JSON -> execute via adb. Screenshots are saved under `reports/emulator_agent/`.

## Governance and Reproducibility

- Deterministic split manifests saved to `data/open/splits/splits.json`
- Conversion metadata saved to `data/open/converted/conversion_info.json`
- Validation enforces schema and action semantics
- Test suite required before major pipeline changes

## Quality Gates

Before merging or launching long training runs:

```bash
python -m pytest -q
python scripts/check_datasets.py
python -m android_gui_agent.dataset.validator --input data/open/splits/train.jsonl --check-images --max-records 200
```

## Troubleshooting

### `Parquet files are Git LFS pointers`

```bash
git -C data/open/raw/screenspot lfs pull
```

### `ms-swift CLI not found`

```bash
pip install ms-swift
python -c "import swift; print('ok')"
```

### W&B logs not visible

Verify variables:

```bash
echo $WANDB_API_KEY
echo $WANDB_PROJECT
echo $WANDB_RUN_NAME
```

## Security Notes

- Never commit real API keys
- `.env` is ignored by `.gitignore`
- Prefer short-lived credentials in hosted GPU environments

## Documentation

- `docs/PROJECT_RUNBOOK.md` (full operations)
- `docs/README.md` (documentation index)
- `docs/dataset_download_guide.md` (dataset + licensing)
- `docs/existing_datasets.md` (dataset source overview)

## References

- AndroidWorld: https://github.com/google-research/android_world
- ms-swift docs: https://swift.readthedocs.io/
- Weights & Biases docs: https://docs.wandb.ai/
- ScreenSpot dataset: https://huggingface.co/datasets/rootsautomation/ScreenSpot
