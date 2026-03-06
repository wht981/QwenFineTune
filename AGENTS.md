# PROJECT KNOWLEDGE BASE

**Generated:** 2026-03-06 11:02:11 Europe/London
**Commit:** n/a
**Branch:** n/a

## OVERVIEW
Bootstrap repo for an Android GUI agent workflow (dataset prep, validation, training wrapper, eval, demo smoke checks).
Primary stack: Python + pytest + ms-swift wrappers, with Windows PowerShell and Unix shell dataset helpers.

## STRUCTURE
```text
./
|- android_gui_agent/     # core package
|- scripts/               # CLI wrappers and ops helpers
|- tests/                 # pytest suite mapped to package modules
|- data/                  # raw/open data and converted artifacts
|- docs/                  # dataset and execution notes
|- reports/               # generated benchmark/eval outputs
`- .sisyphus/             # planning artifacts
```

## WHERE TO LOOK
| Task | Location | Notes |
|---|---|---|
| Run all checks | `scripts/run_wave.py` + `android_gui_agent/scripts/run_wave.py` | Root file is a thin path wrapper |
| Validate dataset JSONL | `android_gui_agent/dataset/validator.py` | Uses JSON schema + action payload checks |
| Convert ScreenSpot parquet | `scripts/prepare_open_data.py` / `scripts/prepare_open_data_fast.py` | Fast variant also extracts embedded bytes |
| Training command assembly | `android_gui_agent/training/train.py` | Builds `swift sft` CLI args |
| Grounding metrics | `android_gui_agent/evaluation/grounding.py` | Distance@50/100 and mean distance |
| Demo endpoint | `android_gui_agent/demo/app.py` | Minimal Gradio demo |
| Environment checks | `android_gui_agent/environment/health_check.py` | `--soft-fail` and strict behavior |

## CODE MAP
LSP symbols unavailable in this workspace; map built from static scans and tests.

| Symbol | Type | Location | Refs | Role |
|---|---|---|---:|---|
| `main` | function | `android_gui_agent/training/train.py` | medium | training command entrypoint |
| `validate_jsonl` | function | `android_gui_agent/dataset/validator.py` | medium | schema + semantic record checks |
| `normalize_coordinate` | function | `android_gui_agent/dataset/action_space.py` | medium | 0-1000 coordinate normalization |
| `main` | function | `android_gui_agent/evaluation/grounding.py` | medium | offline grounding report writer |
| `main` | function | `android_gui_agent/scripts/run_wave.py` | high | multi-wave orchestration |

## CONVENTIONS
- Prefer module execution for core package CLIs: `python -m android_gui_agent.<module>`.
- Root `scripts/*.py` are often wrappers that inject repo root into `sys.path` then call package code.
- `pytest.ini` scopes discovery to `tests/`; data and planning dirs are intentionally excluded.
- Dependency management uses `requirements.txt` + `environment.yml` (no `pyproject.toml`).

## ANTI-PATTERNS (THIS PROJECT)
- Do not add `android-world` directly to `requirements.txt`; setup doc requires source install.
- Do not treat Git LFS pointer parquet files as real data; pull LFS before conversion.
- Do not assume Android emulator is present in every host; `--soft-fail` exists for health checks.

## UNIQUE STYLES
- Explicit bootstrap framing: some benchmarks are pipeline smoke artifacts, not quality claims.
- Dataset pipeline favors deterministic JSONL emit with `ensure_ascii=True`.
- Cross-platform ops strategy: both `.ps1` and `.sh` download/bootstrap scripts are maintained.

## COMMANDS
```bash
python -m pytest -q
python scripts/run_wave.py --wave all
python scripts/check_android_env.py --soft-fail
python scripts/benchmark_vram.py --model Qwen/Qwen2.5-VL-3B-Instruct --ranks 16,32,64,128
python -m android_gui_agent.dataset.validator --input android_gui_agent/data/sft/sample_data.jsonl
python -m android_gui_agent.evaluation.grounding --predictions android_gui_agent/evaluation/baselines/random.json --ground_truth android_gui_agent/evaluation/test_sets/test_20.json --output reports/eval_report.json
python scripts/check_datasets.py
python scripts/prepare_open_data_fast.py --input data/open/raw/screenspot/data --image-root data/open/raw/screenspot --output data/open/converted/screenspot_train.jsonl --max-samples 200
```

## NOTES
- `data/open/raw/screenspot/_extracted/` is asset-heavy; keep guidance at parent level, not per-asset folder.
- `.sisyphus/plans/android-gui-agent.md` is planning context, not runtime source of truth.
- See local overrides for focused guidance:
  - `android_gui_agent/AGENTS.md`
  - `scripts/AGENTS.md`
  - `tests/AGENTS.md`
