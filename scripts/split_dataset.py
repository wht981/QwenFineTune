from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def choose_split(record: dict, seed: int, train_pct: int, val_pct: int) -> str:
    rec_id = ""
    images = record.get("images", [])
    if images:
        rec_id = str(images[0])
    key = f"{seed}:{rec_id}"
    bucket = int(hashlib.md5(key.encode("utf-8")).hexdigest(), 16) % 100
    if bucket < train_pct:
        return "train"
    if bucket < train_pct + val_pct:
        return "val"
    return "test"


def main() -> int:
    parser = argparse.ArgumentParser(description="Deterministically split JSONL dataset")
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--train", type=int, default=80)
    parser.add_argument("--val", type=int, default=10)
    parser.add_argument("--test", type=int, default=10)
    args = parser.parse_args()

    if args.train + args.val + args.test != 100:
        raise SystemExit("train+val+test must equal 100")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    out_paths = {
        "train": args.output_dir / "train.jsonl",
        "val": args.output_dir / "val.jsonl",
        "test": args.output_dir / "test.jsonl",
    }
    fhs = {k: p.open("w", encoding="utf-8") for k, p in out_paths.items()}
    manifest = {}
    counts = {"train": 0, "val": 0, "test": 0}

    try:
        with args.input.open("r", encoding="utf-8") as src:
            for line in src:
                line = line.strip()
                if not line:
                    continue
                record = json.loads(line)
                split = choose_split(record, args.seed, args.train, args.val)
                fhs[split].write(json.dumps(record, ensure_ascii=True) + "\n")
                counts[split] += 1
                rec_key = (record.get("images") or [f"row_{sum(counts.values())}"])[0]
                manifest[str(rec_key)] = split
    finally:
        for fh in fhs.values():
            fh.close()

    (args.output_dir / "splits.json").write_text(
        json.dumps(
            {
                "seed": args.seed,
                "ratios": {"train": args.train, "val": args.val, "test": args.test},
                "counts": counts,
                "manifest": manifest,
            },
            ensure_ascii=True,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"split counts: {counts}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
