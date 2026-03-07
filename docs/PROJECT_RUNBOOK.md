# Android GUI Agent Project Runbook

This runbook is the single source of truth for running the project end-to-end:

- environment checks
- dataset download and preparation
- deterministic split and validation
- local and Docker/Vast.ai training
- Weights & Biases tracking
- evaluation and troubleshooting

---

## 1) Scope and Goals

This repository focuses on a reproducible Android GUI Agent bootstrap workflow:

1. Acquire open dataset assets
2. Convert to SFT JSONL format (`messages` + `images`)
3. Validate data quality and image paths
4. Split deterministically into train/val/test
5. Run SFT training (ms-swift)
6. Evaluate and iterate

---

## 2) Prerequisites

### 2.1 Software

- Python 3.11+
- Git + Git LFS
- Optional: Docker with NVIDIA runtime
- Optional: Android Emulator + ADB (for environment checks and real collection)

### 2.2 Install dependencies

```bash
pip install -r requirements.txt
```

Optional conda environment:

```bash
conda env create -f environment.yml
conda activate android-gui-agent
```

---

## 3) Verify Baseline Health

```bash
python -m pytest -q
python scripts/check_datasets.py
python scripts/check_android_env.py --soft-fail
```

Expected:

- tests pass
- dataset check reports `[OK]`
- android env check can soft-fail on hosts without emulator

---

## 4) Dataset Workflows

## 4.1 Windows one-click dataset bootstrap

Default stable mode (skips google-research sync for Windows path stability):

```powershell
powershell -ExecutionPolicy Bypass -File scripts/datasets_one_click.ps1
```

Include google-research sparse sync (optional):

```powershell
powershell -ExecutionPolicy Bypass -File scripts/datasets_one_click.ps1 -IncludeGoogleResearch
```

## 4.2 Unix dataset bootstrap

```bash
bash scripts/download_datasets.sh
python scripts/check_datasets.py
```

If LFS not available in bash/WSL:

```bash
sudo apt update && sudo apt install -y git-lfs
git lfs install
```

---

## 5) Open Data -> SFT JSONL -> Split -> Validate

### 5.1 Convert ScreenSpot parquet to JSONL

Use fast converter (supports embedded image bytes extraction):

```bash
python scripts/prepare_open_data_fast.py \
  --input data/open/raw/screenspot/data \
  --image-root data/open/raw/screenspot \
  --output data/open/converted/screenspot_train.jsonl \
  --max-samples 1000
```

Outputs:

- `data/open/converted/screenspot_train.jsonl`
- `data/open/converted/conversion_info.json`
- extracted images under `data/open/raw/screenspot/_extracted/`

### 5.2 Validate converted JSONL

```bash
python -m android_gui_agent.dataset.validator \
  --input data/open/converted/screenspot_train.jsonl \
  --check-images \
  --max-records 200
```

### 5.3 Deterministic split

```bash
python scripts/split_dataset.py \
  --input data/open/converted/screenspot_train.jsonl \
  --output-dir data/open/splits \
  --seed 42 --train 80 --val 10 --test 10
```

Generated files:

- `data/open/splits/train.jsonl`
- `data/open/splits/val.jsonl`
- `data/open/splits/test.jsonl`
- `data/open/splits/splits.json` (seed + manifest + counts)

### 5.4 Validate split output

```bash
python -m android_gui_agent.dataset.validator \
  --input data/open/splits/train.jsonl \
  --check-images --max-records 100
```

---

## 6) Training (ms-swift)

### 6.1 Dry-run (recommended first)

```bash
python -m android_gui_agent.training.train \
  --config android_gui_agent/configs/train_12gb.yaml \
  --data data/open/splits/train.jsonl \
  --max_steps 1 \
  --dataset-limit 50 \
  --dry-run
```

### 6.2 Actual short run

```bash
python -m android_gui_agent.training.train \
  --config android_gui_agent/configs/train_24gb.yaml \
  --data data/open/splits/train.jsonl \
  --max_steps 200 \
  --dataset-limit 500
```

### 6.3 Weights & Biases logging

Set environment variables:

```bash
export WANDB_API_KEY=xxxxx
export WANDB_PROJECT=android-gui-agent
export WANDB_RUN_NAME=exp-open-001
```

Then run training with reporting:

```bash
python -m android_gui_agent.training.train \
  --config android_gui_agent/configs/train_24gb.yaml \
  --data data/open/splits/train.jsonl \
  --max_steps 200 \
  --dataset-limit 500 \
  --report-to wandb \
  --wandb-project android-gui-agent \
  --run-name exp-open-001
```

### 6.4 Inference with trained LoRA checkpoint

After training, pick a checkpoint such as `output/train_24gb/checkpoint-200`:

```bash
python -m android_gui_agent.inference.infer \
  --model Qwen/Qwen2.5-VL-3B-Instruct \
  --adapter output/train_24gb/checkpoint-200 \
  --image path/to/screenshot.png \
  --instruction "Tap settings" \
  --output reports/predicted_action.json
```

Run Gradio demo in real inference mode:

```bash
python -m android_gui_agent.demo.app \
  --no-dummy \
  --model Qwen/Qwen2.5-VL-3B-Instruct \
  --adapter output/train_24gb/checkpoint-200
```

Run emulator control loop (prompt -> action -> adb execution):

```bash
python -m android_gui_agent.inference.emulator_agent \
  --prompt "Open Settings and scroll down" \
  --model Qwen/Qwen2.5-VL-3B-Instruct \
  --adapter output/train_24gb/checkpoint-200 \
  --max-steps 8
```

Notes:
- Requires a connected emulator/device in `adb devices`.
- For multiple devices, pass `--device <serial>`.
- Generated step screenshots are saved in `reports/emulator_agent/`.

---

## 7) Docker / Vast.ai End-to-End

## 7.1 Build image

```bash
docker build -f Dockerfile.vast -t qwen-gui-agent:vast .
```

## 7.2 One-command pipeline (download -> prepare -> split -> train)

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

Environment variables used by `scripts/docker_run_all.sh`:

- `DOWNLOAD_DATASETS` (0/1)
- `PREPARE_DATA` (0/1)
- `RUN_TRAIN` (0/1)
- `MAX_SAMPLES`
- `SPLIT_SEED`
- `MAX_VALIDATE_RECORDS`
- `TRAIN_MAX_STEPS`
- `DATASET_LIMIT`
- `TRAIN_CONFIG`
- `WANDB_API_KEY`
- `WANDB_PROJECT`
- `WANDB_RUN_NAME`

## 7.3 docker compose option

```bash
WANDB_API_KEY=xxxxx docker compose -f docker-compose.vast.yml up --build
```

---

## 8) Evaluation

Grounding metrics run:

```bash
python -m android_gui_agent.evaluation.grounding \
  --predictions android_gui_agent/evaluation/baselines/random.json \
  --ground_truth android_gui_agent/evaluation/test_sets/test_20.json \
  --output reports/eval_report.json
```

---

## 9) Android Environment Checks

Soft check (non-blocking):

```bash
python scripts/check_android_env.py --soft-fail
```

Strict check (requires emulator + gRPC 8554):

```bash
python scripts/check_android_env.py --strict
```

---

## 10) Troubleshooting

### 10.1 `Parquet files are Git LFS pointers`

Cause: LFS objects not pulled.

Fix:

```bash
git -C data/open/raw/screenspot lfs pull
```

### 10.2 `google_research_missing_android_in_the_wild_subdir`

On Windows one-click default flow, this can be expected (non-blocking warning).
Enable google-research sync only if needed:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/datasets_one_click.ps1 -IncludeGoogleResearch
```

### 10.3 Validator reports `literal \n sequence`

Cause: dataset user content contains `\\n` text instead of real newline.
Re-run conversion with current scripts; fixed converter writes real newline.

### 10.4 `ms-swift CLI not found`

Install and verify:

```bash
pip install ms-swift
python -c "import swift; print('ok')"
```

---

## 11) Reproducibility Checklist

- [ ] `python -m pytest -q` passes
- [ ] `python scripts/check_datasets.py` returns `[OK]`
- [ ] conversion JSONL exists and validates
- [ ] split files and `splits.json` generated
- [ ] dry-run training command succeeds
- [ ] W&B run is visible (if enabled)

---

## 12) Official References

- AndroidWorld: https://github.com/google-research/android_world
- ms-swift docs: https://swift.readthedocs.io/
- W&B docs: https://docs.wandb.ai/
- ScreenSpot dataset: https://huggingface.co/datasets/rootsautomation/ScreenSpot
