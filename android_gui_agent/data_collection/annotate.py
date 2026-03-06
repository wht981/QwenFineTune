from __future__ import annotations

import argparse
import json
from pathlib import Path


def build_sample_record(i: int, task: str) -> dict:
    return {
        "messages": [
            {
                "role": "system",
                "content": "You are an Android GUI Agent. Return JSON action only.",
            },
            {"role": "user", "content": f"<image>\\nTask: {task}"},
            {"role": "assistant", "content": '{"action":"click","x":500,"y":500}'},
        ],
        "images": [f"android_gui_agent/data/raw/{task}_{i:03d}.jpg"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate bootstrap annotated samples")
    parser.add_argument("--task", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--num_samples", type=int, default=5)
    args = parser.parse_args()

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as fh:
        for i in range(1, args.num_samples + 1):
            fh.write(
                json.dumps(build_sample_record(i, args.task), ensure_ascii=True) + "\n"
            )
    print(f"wrote {args.num_samples} rows to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
