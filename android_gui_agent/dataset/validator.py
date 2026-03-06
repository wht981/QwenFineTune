from __future__ import annotations

import argparse
import json
from pathlib import Path

import jsonschema

from android_gui_agent.dataset.action_space import ActionType


def load_schema(schema_path: Path) -> dict:
    return json.loads(schema_path.read_text(encoding="utf-8"))


def _validate_action_payload(payload: dict) -> None:
    action = payload.get("action")
    if action not in {a.value for a in ActionType}:
        raise ValueError(f"unsupported action: {action}")
    if (
        "x" in payload
        and payload["x"] is not None
        and not (0 <= int(payload["x"]) <= 1000)
    ):
        raise ValueError("x out of range [0,1000]")
    if (
        "y" in payload
        and payload["y"] is not None
        and not (0 <= int(payload["y"]) <= 1000)
    ):
        raise ValueError("y out of range [0,1000]")

    if action in {ActionType.CLICK.value, ActionType.LONG_PRESS.value}:
        if "x" not in payload or "y" not in payload:
            raise ValueError(f"{action} requires x and y")
        if payload.get("x") is None or payload.get("y") is None:
            raise ValueError(f"{action} requires non-null x and y")
    elif action == ActionType.SCROLL.value:
        direction = payload.get("direction")
        if direction not in {"up", "down", "left", "right"}:
            raise ValueError("scroll requires direction in {up,down,left,right}")
    elif action == ActionType.INPUT_TEXT.value:
        text = payload.get("text")
        if not isinstance(text, str) or not text.strip():
            raise ValueError("input_text requires non-empty text")


def validate_jsonl(
    input_path: Path,
    schema: dict,
    check_images: bool = False,
    max_records: int | None = None,
) -> tuple[int, int, list[str]]:
    passed = 0
    total = 0
    errors: list[str] = []

    with input_path.open("r", encoding="utf-8") as fh:
        for i, line in enumerate(fh, start=1):
            line = line.strip()
            if not line:
                continue
            if max_records is not None and total >= max_records:
                break
            total += 1
            try:
                record = json.loads(line)
                jsonschema.validate(record, schema)
                user_msgs = [
                    m for m in record.get("messages", []) if m.get("role") == "user"
                ]
                if not user_msgs or "<image>" not in user_msgs[0].get("content", ""):
                    raise ValueError("first user message must contain <image>")
                if "\\n" in user_msgs[0].get("content", ""):
                    raise ValueError("user message contains literal \\n sequence; use real newline")
                assistant_msgs = [
                    m
                    for m in record.get("messages", [])
                    if m.get("role") == "assistant"
                ]
                if not assistant_msgs:
                    raise ValueError("assistant message missing")
                action_payload = json.loads(assistant_msgs[0].get("content", "{}"))
                if not isinstance(action_payload, dict):
                    raise ValueError("assistant content must be a JSON object")
                _validate_action_payload(action_payload)
                if check_images:
                    for img in record.get("images", []):
                        if not Path(img).exists():
                            raise ValueError(f"image not found: {img}")
                passed += 1
            except Exception as exc:  # noqa: BLE001
                errors.append(f"line {i}: {exc}")

    return passed, total, errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate Android GUI Agent SFT JSONL")
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument(
        "--schema",
        type=Path,
        default=Path("android_gui_agent/dataset/schemas/sft_record.schema.json"),
    )
    parser.add_argument("--check-images", action="store_true")
    parser.add_argument(
        "--max-records",
        type=int,
        default=None,
        help="Validate only first N records (faster for large files)",
    )
    args = parser.parse_args()

    schema = load_schema(args.schema)
    passed, total, errors = validate_jsonl(
        args.input,
        schema,
        check_images=args.check_images,
        max_records=args.max_records,
    )
    print(f"Validation passed: {passed}/{total}")
    if errors:
        print("Errors:")
        for err in errors[:20]:
            print(f"- {err}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
