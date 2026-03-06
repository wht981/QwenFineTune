# Android GUI Agent (Bootstrap)

This repository contains the executable bootstrap for the formal work plan in `.sisyphus/plans/android-gui-agent.md`.

Note: current VRAM benchmark and grounding baseline are bootstrap smoke artifacts. They validate pipeline wiring, not model quality.

## Installation

```bash
pip install -r requirements.txt
```

Optional conda setup:

```bash
conda env create -f environment.yml
conda activate android-gui-agent
```

## Quick Checks

```bash
python -m pytest -q
python scripts/check_android_env.py --soft-fail
python scripts/benchmark_vram.py --model Qwen/Qwen2.5-VL-3B-Instruct --ranks 16,32,64,128
python -m android_gui_agent.dataset.validator --input android_gui_agent/data/sft/sample_data.jsonl
python -m android_gui_agent.evaluation.grounding --predictions android_gui_agent/evaluation/baselines/random.json --ground_truth android_gui_agent/evaluation/test_sets/test_20.json --output reports/eval_report.json
python scripts/smoke_gradio.py
python scripts/run_wave.py --wave all
python scripts/check_datasets.py
```

`scripts/smoke_gradio.py` defaults to soft-skip when `gradio`/`gradio_client` are not installed.
Use strict mode to fail hard:

```bash
python scripts/smoke_gradio.py --strict
```

## ms-swift Dry Run

```bash
python -m android_gui_agent.training.train \
  --config android_gui_agent/configs/train_12gb.yaml \
  --data android_gui_agent/data/sft/sample_data.jsonl \
  --max_steps 1 \
  --dataset-limit 5 \
  --dry-run
```

## AndroidWorld Setup

Use the official-source instructions in `android_gui_agent/environment/setup_androidworld.md`.

## Windows One-Click Dataset Bootstrap

```powershell
powershell -ExecutionPolicy Bypass -File scripts/datasets_one_click.ps1
```

By default this one-click flow skips `google-research` sync on Windows for stability.
If you explicitly want AITW sync from google-research:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/datasets_one_click.ps1 -IncludeGoogleResearch
```
## Open Dataset Pipeline (ScreenSpot)

After LFS download completes:

```powershell
python scripts/prepare_open_data_fast.py \
  --input data/open/raw/screenspot/data \
  --image-root data/open/raw/screenspot \
  --output data/open/converted/screenspot_train.jsonl \
  --max-samples 1000

python -m android_gui_agent.dataset.validator \
  --input data/open/converted/screenspot_train.jsonl \
  --check-images --max-records 200

python scripts/split_dataset.py \
  --input data/open/converted/screenspot_train.jsonl \
  --output-dir data/open/splits \
  --seed 42 --train 80 --val 10 --test 10

python -m android_gui_agent.dataset.validator \
  --input data/open/splits/train.jsonl \
  --check-images --max-records 100
```

## Further Reading

- `docs/PROJECT_RUNBOOK.md`
- `docs/dataset_download_guide.md`
- `docs/existing_datasets.md`
- `android_gui_agent/AGENTS.md`
- `scripts/AGENTS.md`

## Vast.ai Docker One-Click (Download -> Prepare -> Split -> Train + W&B)

Build image:

```bash
docker build -f Dockerfile.vast -t qwen-gui-agent:vast .
```

Run all steps in one container:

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
  -v $(pwd):/workspace/QwenFineTune \
  qwen-gui-agent:vast
```

Compose option:

```bash
WANDB_API_KEY=xxx docker compose -f docker-compose.vast.yml up --build
```

If you want dry-run training in container:

```bash
docker run --gpus all --rm -it \
  --entrypoint bash \
  -e RUN_TRAIN=1 \
  -e TRAIN_MAX_STEPS=1 \
  -e DATASET_LIMIT=50 \
  -v $(pwd):/workspace/QwenFineTune \
  qwen-gui-agent:vast -lc "python -m android_gui_agent.training.train --config android_gui_agent/configs/train_24gb.yaml --data data/open/splits/train.jsonl --max_steps 1 --dataset-limit 50 --dry-run --report-to wandb --wandb-project android-gui-agent --run-name vast-dryrun"
```
