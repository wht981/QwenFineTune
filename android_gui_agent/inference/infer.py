from __future__ import annotations

import argparse
import json
from pathlib import Path


def dummy_infer(_image: Path, instruction: str) -> dict:
    action = "click"
    if "scroll" in instruction.lower():
        return {"action": "scroll", "direction": "down"}
    if "back" in instruction.lower():
        return {"action": "navigate_back"}
    return {"action": action, "x": 500, "y": 500}


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run local inference for Android GUI Agent"
    )
    parser.add_argument("--model", required=True)
    parser.add_argument("--image", required=True, type=Path)
    parser.add_argument("--instruction", required=True)
    parser.add_argument("--output", default="output.json", type=Path)
    args = parser.parse_args()

    result = dummy_infer(args.image, args.instruction)
    args.output.write_text(json.dumps(result, ensure_ascii=True), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
