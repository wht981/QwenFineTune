from __future__ import annotations

import argparse
import json
from pathlib import Path


def run_mock(ranks: list[int]) -> list[dict]:
    rows = []
    base = 7800
    for rank in ranks:
        rows.append(
            {
                "lora_rank": rank,
                "estimated_vram_mb": base + rank * 35,
                "mode": "mock",
            }
        )
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Benchmark VRAM footprint for LoRA ranks"
    )
    parser.add_argument("--model", required=True)
    parser.add_argument(
        "--ranks", required=True, help="Comma-separated, e.g. 16,32,64,128"
    )
    parser.add_argument("--output", default="reports/vram_benchmark.txt")
    parser.add_argument("--json", default="reports/vram_benchmark.json")
    args = parser.parse_args()

    ranks = [int(x.strip()) for x in args.ranks.split(",") if x.strip()]
    rows = run_mock(ranks)

    out_txt = Path(args.output)
    out_json = Path(args.json)
    out_txt.parent.mkdir(parents=True, exist_ok=True)

    lines = [f"Model: {args.model}"]
    for row in rows:
        lines.append(
            f"LoRA r={row['lora_rank']}: {row['estimated_vram_mb']} MB ({row['mode']})"
        )
    out_txt.write_text("\n".join(lines) + "\n", encoding="utf-8")
    out_json.write_text(json.dumps(rows, indent=2), encoding="utf-8")
    print(f"Wrote {out_txt}")
    print(f"Wrote {out_json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
