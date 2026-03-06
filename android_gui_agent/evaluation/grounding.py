from __future__ import annotations

import argparse
import json
import math
from pathlib import Path


def distance(a: tuple[float, float], b: tuple[float, float]) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate click grounding accuracy")
    parser.add_argument("--predictions", required=True, type=Path)
    parser.add_argument("--ground_truth", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    preds = json.loads(args.predictions.read_text(encoding="utf-8"))
    gts = json.loads(args.ground_truth.read_text(encoding="utf-8"))
    if len(preds) != len(gts):
        raise ValueError("predictions and ground_truth lengths differ")

    dists = []
    for p, g in zip(preds, gts):
        dists.append(distance((p["x"], p["y"]), (g["x"], g["y"])))

    n = len(dists) or 1
    result = {
        "count": len(dists),
        "distance_50px_accuracy": sum(1 for d in dists if d <= 50) / n,
        "distance_100px_accuracy": sum(1 for d in dists if d <= 100) / n,
        "mean_distance": sum(dists) / n,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
