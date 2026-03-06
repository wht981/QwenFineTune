from __future__ import annotations

import argparse
import os
import importlib.util
import shutil
import subprocess
import sys
from pathlib import Path

import yaml


def _has_module(module_name: str) -> bool:
    try:
        return importlib.util.find_spec(module_name) is not None
    except ModuleNotFoundError:
        return False


def resolve_swift_prefix() -> list[str] | None:
    if _has_module("swift.cli.sft"):
        return [sys.executable, "-m", "swift.cli.sft"]
    if _has_module("swift.cli.main"):
        return [sys.executable, "-m", "swift.cli.main", "sft"]
    for candidate in ("swift", "swift.exe"):
        path = shutil.which(candidate)
        if path:
            return [path]
    if _has_module("swift.__main__"):
        return [sys.executable, "-m", "swift", "sft"]
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description="Run ms-swift SFT training")
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--data", required=True, type=Path)
    parser.add_argument("--max_steps", type=int, default=100)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument(
        "--dataset-limit", type=int, default=0, help="Use first N samples via dataset#N"
    )
    parser.add_argument("--report-to", default=None, help="Trainer report target, e.g. wandb")
    parser.add_argument("--run-name", default=None, help="Training run name")
    parser.add_argument("--wandb-project", default=None, help="Weights & Biases project name")
    args = parser.parse_args()

    cfg = yaml.safe_load(args.config.read_text(encoding="utf-8"))
    dataset_arg = str(args.data)
    if args.dataset_limit > 0:
        dataset_arg = f"{dataset_arg}#{args.dataset_limit}"

    swift_prefix = resolve_swift_prefix()
    if not swift_prefix:
        print(
            "ms-swift CLI not found: expected `swift` in PATH or python module `swift`."
        )
        print("Install/verify with: pip install ms-swift")
        print("Then re-open shell or ensure Scripts directory is on PATH.")
        return 2

    cmd = swift_prefix + [
        "--model",
        str(cfg["model"]),
        "--dataset",
        dataset_arg,
        "--train_type",
        str(cfg.get("train_type", "lora")),
        "--lora_rank",
        str(cfg.get("lora_rank", 32)),
        "--lora_alpha",
        str(cfg.get("lora_alpha", 64)),
        "--target_modules",
        str(cfg.get("target_modules", "all-linear")),
        "--max_steps",
        str(args.max_steps),
        "--output_dir",
        str(cfg.get("output_dir", "output/train")),
    ]
    passthrough = {
        "torch_dtype": "--torch_dtype",
        "learning_rate": "--learning_rate",
        "num_train_epochs": "--num_train_epochs",
        "per_device_train_batch_size": "--per_device_train_batch_size",
        "gradient_accumulation_steps": "--gradient_accumulation_steps",
        "max_length": "--max_length",
        "max_pixels": "--max_pixels",
    }
    for key, flag in passthrough.items():
        if key in cfg and cfg[key] is not None:
            cmd.extend([flag, str(cfg[key])])
    if args.dry_run:
        cmd.extend(
            ["--eval_strategy", "no", "--save_strategy", "no", "--logging_steps", "1"]
        )

    report_to = args.report_to or cfg.get("report_to") or os.getenv("REPORT_TO")
    if report_to:
        cmd.extend(["--report_to", str(report_to)])

    run_name = args.run_name or cfg.get("run_name") or os.getenv("RUN_NAME")
    if run_name:
        cmd.extend(["--run_name", str(run_name)])

    wandb_project = (
        args.wandb_project
        or cfg.get("wandb_project")
        or os.getenv("WANDB_PROJECT")
    )
    if wandb_project:
        os.environ["WANDB_PROJECT"] = str(wandb_project)

    if os.getenv("WANDB_API_KEY"):
        os.environ.setdefault("WANDB_MODE", os.getenv("WANDB_MODE", "online"))

    print("Executing:", " ".join(cmd))
    return subprocess.run(cmd, check=False).returncode


if __name__ == "__main__":
    raise SystemExit(main())
