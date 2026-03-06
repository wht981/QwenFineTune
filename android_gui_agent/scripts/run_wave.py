from __future__ import annotations

import argparse
import subprocess
from dataclasses import dataclass


@dataclass(frozen=True)
class Step:
    name: str
    command: list[str]


WAVES: dict[str, list[Step]] = {
    "wave0": [
        Step(
            "android_env_health",
            ["python", "scripts/check_android_env.py", "--soft-fail"],
        ),
        Step(
            "dataset_research_exists",
            [
                "python",
                "-c",
                "from pathlib import Path; p=Path('docs/existing_datasets.md'); print(p.exists()); raise SystemExit(0 if p.exists() else 1)",
            ],
        ),
        Step(
            "vram_benchmark",
            [
                "python",
                "scripts/benchmark_vram.py",
                "--model",
                "Qwen/Qwen2.5-VL-3B-Instruct",
                "--ranks",
                "16,32,64,128",
            ],
        ),
    ],
    "wave1": [
        Step("pytest", ["python", "-m", "pytest", "-q"]),
        Step(
            "validate_sft_sample",
            [
                "python",
                "-m",
                "android_gui_agent.dataset.validator",
                "--input",
                "android_gui_agent/data/sft/sample_data.jsonl",
            ],
        ),
    ],
    "wave2": [
        Step(
            "grounding_eval",
            [
                "python",
                "-m",
                "android_gui_agent.evaluation.grounding",
                "--predictions",
                "android_gui_agent/evaluation/baselines/random.json",
                "--ground_truth",
                "android_gui_agent/evaluation/test_sets/test_20.json",
                "--output",
                "reports/eval_report.json",
            ],
        ),
    ],
}


def run_step(step: Step) -> int:
    print(f"[run_wave] {step.name}: {' '.join(step.command)}")
    return subprocess.run(step.command, check=False).returncode


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run Android GUI Agent execution waves"
    )
    parser.add_argument("--wave", choices=sorted(WAVES.keys()) + ["all"], default="all")
    args = parser.parse_args()

    selected = sorted(WAVES.keys()) if args.wave == "all" else [args.wave]
    for wave in selected:
        print(f"=== Running {wave} ===")
        for step in WAVES[wave]:
            code = run_step(step)
            if code != 0:
                print(f"[run_wave] failed at {step.name} with code {code}")
                return code
    print("[run_wave] success")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
