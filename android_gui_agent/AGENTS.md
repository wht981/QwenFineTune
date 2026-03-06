# PACKAGE KNOWLEDGE BASE

## OVERVIEW
Core Python package for Android GUI agent bootstrap flows: data collection, dataset shaping, training command assembly, inference stub, evaluation, and demo endpoint.

## STRUCTURE
```text
android_gui_agent/
|- configs/          # train_12gb.yaml, train_24gb.yaml
|- data_collection/  # screenshot/recorder/annotate bootstrap pipeline
|- dataset/          # action space + JSONL schema validation + builders
|- environment/      # Android emulator + gRPC health checks
|- evaluation/       # grounding metric CLI + baseline/test sets
|- inference/        # local inference stub + JSON output
|- scripts/          # package-level operational runners
|- training/         # ms-swift command builder
`- demo/             # minimal Gradio UI
```

## WHERE TO LOOK
| Task | Location | Notes |
|---|---|---|
| Action schema / coordinate scale | `dataset/action_space.py` | 0-1000 normalization helpers |
| Record validation | `dataset/validator.py` | JSON Schema + semantic checks (`<image>`, action payload) |
| Trajectory to SFT conversion | `dataset/sft_builder.py` | Emits deterministic JSONL with `ensure_ascii=True` |
| Training invocation | `training/train.py` | Constructs `swift sft` args from YAML config |
| Health checks | `environment/health_check.py` | `adb` + gRPC checks, supports `--soft-fail` |
| Grounding metrics | `evaluation/grounding.py` | Distance@50/100 + mean distance output |
| Demo entrypoint | `demo/app.py` | `gradio.Blocks` submit flow |

## CONVENTIONS
- Keep module CLIs import-safe and runnable via `python -m android_gui_agent.<module>`.
- CLI entry blocks should return exit codes via `raise SystemExit(main())`.
- JSON outputs in dataset/builders should use `ensure_ascii=True` for stable artifacts.
- Config-first training pattern: YAML in `configs/`, no hardcoded experiment variants in code.

## ANTI-PATTERNS
- Do not add `android-world` to `requirements.txt`; source install is documented in `environment/setup_androidworld.md`.
- Do not bypass action payload range checks (`x/y` must remain within 0..1000).
- Do not convert/open datasets without handling Git LFS pointer parquet files first.

## QUICK COMMANDS
```bash
python -m android_gui_agent.dataset.validator --input android_gui_agent/data/sft/sample_data.jsonl
python -m android_gui_agent.training.train --config android_gui_agent/configs/train_12gb.yaml --data android_gui_agent/data/sft/sample_data.jsonl --max_steps 1 --dataset-limit 5 --dry-run
python -m android_gui_agent.evaluation.grounding --predictions android_gui_agent/evaluation/baselines/random.json --ground_truth android_gui_agent/evaluation/test_sets/test_20.json --output reports/eval_report.json
python -m android_gui_agent.environment.health_check --soft-fail
python -m android_gui_agent.demo.app
```

## NOTES
- `checkpoints/` and `data/` under this package are runtime artifact locations; avoid adding guidance files there.
- Prefer parent guidance from root `AGENTS.md` for repo-wide behavior; this file only carries package-specific deltas.
