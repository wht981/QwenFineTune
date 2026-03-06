# TESTS KNOWLEDGE BASE

## OVERVIEW
Pytest suite mapped one-to-one to package modules; validates CLI behavior, JSON outputs, converters, and utility functions.

## STRUCTURE
```text
tests/
|- test_action_space.py
|- test_annotate.py
|- test_grounding.py
|- test_health_check.py
|- test_infer.py
|- test_recorder.py
|- test_screenshot.py
|- test_sft_builder.py
|- test_train_cmd.py
`- test_validator.py
```

## WHERE TO LOOK
| If changing | Run at least |
|---|---|
| `android_gui_agent/dataset/action_space.py` | `python -m pytest -q tests/test_action_space.py` |
| `android_gui_agent/dataset/validator.py` | `python -m pytest -q tests/test_validator.py` |
| `android_gui_agent/dataset/sft_builder.py` | `python -m pytest -q tests/test_sft_builder.py` |
| `android_gui_agent/training/train.py` | `python -m pytest -q tests/test_train_cmd.py` |
| `android_gui_agent/evaluation/grounding.py` | `python -m pytest -q tests/test_grounding.py` |
| `android_gui_agent/inference/infer.py` | `python -m pytest -q tests/test_infer.py` |
| `android_gui_agent/data_collection/*` | `python -m pytest -q tests/test_annotate.py tests/test_recorder.py tests/test_screenshot.py` |
| `android_gui_agent/environment/health_check.py` | `python -m pytest -q tests/test_health_check.py` |

## CONVENTIONS
- Naming pattern is `test_<module>.py`, aligned with module ownership.
- Use `tmp_path` + `monkeypatch` for CLI and file side-effect tests.
- CLI modules are tested via patched `sys.argv` and direct `main()` calls.

## ANTI-PATTERNS
- Do not couple tests to live emulator/network state for unit tests.
- Do not write tests that depend on mutable external datasets in `data/open/raw/**`.
- Do not silence failures by weakening assertions on action schema or JSON structure.

## QUICK COMMANDS
```bash
python -m pytest -q
python -m pytest -q tests/test_validator.py
python -m pytest -q tests/test_train_cmd.py
python -m pytest -q tests/test_grounding.py
```

## NOTES
- Pytest discovery is constrained by root `pytest.ini` (`testpaths = tests`), so keep new tests in this directory.
