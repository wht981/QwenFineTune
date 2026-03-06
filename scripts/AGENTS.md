# SCRIPTS KNOWLEDGE BASE

## OVERVIEW
Operational entrypoints and wrappers for checks, dataset bootstrap, conversion, smoke tests, and wave orchestration.

## WHERE TO LOOK
| Script | Purpose | Notes |
|---|---|---|
| `run_wave.py` | Root wrapper for wave orchestration | Delegates to `android_gui_agent.scripts.run_wave` |
| `benchmark_vram.py` | Root wrapper for VRAM benchmark | Delegates to package script |
| `check_android_env.py` | Root wrapper for health checks | Delegates to package module |
| `prepare_open_data.py` | Convert parquet to SFT JSONL | Requires image root with accessible files |
| `prepare_open_data_fast.py` | Fast conversion + embedded image extraction | Hard-fails on LFS pointer parquet |
| `check_datasets.py` | Dataset integrity checks | Detects missing paths, LFS pointers, sparse checkout hints |
| `smoke_gradio.py` | Demo API smoke test | Soft-skips missing deps unless `--strict` |
| `download_datasets.sh` | Unix dataset bootstrap | Uses git + git-lfs, sparse checkout for google-research |
| `download_datasets.ps1` / `datasets_one_click.ps1` | Windows bootstrap | One-click flow can skip google-research by design |

## CONVENTIONS
- Root Python scripts are usually thin `sys.path` bootstrap wrappers, not business logic owners.
- Keep cross-platform parity for dataset bootstrap: `.ps1` and `.sh` flows should remain aligned.
- Dataset conversion outputs must be deterministic JSONL (`ensure_ascii=True`, one record per line).

## ANTI-PATTERNS
- Do not run open-data conversion on unresolved Git LFS pointers.
- Do not assume emulator availability in host CI/dev machines; use `--soft-fail` checks where intended.
- Do not move package logic into root wrappers; keep wrappers minimal.

## QUICK COMMANDS
```bash
python scripts/check_datasets.py
python scripts/check_android_env.py --soft-fail
python scripts/run_wave.py --wave all
python scripts/prepare_open_data.py --input data/open/raw/screenspot/data --image-root data/open/raw/screenspot --output data/open/converted/screenspot_train.jsonl --max-samples 200
python scripts/prepare_open_data_fast.py --input data/open/raw/screenspot/data --image-root data/open/raw/screenspot --output data/open/converted/screenspot_train.jsonl --max-samples 200
python scripts/smoke_gradio.py --strict
```

## NOTES
- Avoid adding AGENTS files under `data/open/raw/**`; those directories are source/asset heavy and should inherit root guidance.
