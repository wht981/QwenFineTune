from __future__ import annotations

import argparse
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path


def dummy_infer(_image: Path, instruction: str) -> dict:
    action = "click"
    if "scroll" in instruction.lower():
        return {"action": "scroll", "direction": "down"}
    if "back" in instruction.lower():
        return {"action": "navigate_back"}
    return {"action": action, "x": 500, "y": 500}


def _has_module(module_name: str) -> bool:
    try:
        return importlib.util.find_spec(module_name) is not None
    except ModuleNotFoundError:
        return False


def resolve_swift_prefix() -> list[str] | None:
    if _has_module("swift.cli.infer"):
        return [sys.executable, "-m", "swift.cli.infer"]
    if _has_module("swift.cli.main"):
        return [sys.executable, "-m", "swift.cli.main", "infer"]
    for candidate in ("swift", "swift.exe"):
        path = shutil.which(candidate)
        if path:
            return [path, "infer"]
    if _has_module("swift.__main__"):
        return [sys.executable, "-m", "swift", "infer"]
    return None


def build_swift_infer_command(
    *,
    model: str,
    adapter: str | None,
    infer_backend: str,
    max_new_tokens: int,
    temperature: float,
) -> list[str]:
    swift_prefix = resolve_swift_prefix()
    if not swift_prefix:
        raise RuntimeError(
            "ms-swift CLI not found: expected `swift` in PATH or python module `swift`."
        )

    cmd = swift_prefix + [
        "--model",
        model,
        "--infer_backend",
        infer_backend,
        "--stream",
        "false",
        "--max_new_tokens",
        str(max_new_tokens),
        "--temperature",
        str(temperature),
    ]
    if adapter:
        cmd.extend(["--adapters", adapter])
    return cmd


def _extract_json_candidates(text: str) -> list[str]:
    candidates: list[str] = []
    stack: list[int] = []
    for index, char in enumerate(text):
        if char == "{":
            stack.append(index)
        elif char == "}" and stack:
            start = stack.pop()
            candidates.append(text[start : index + 1])
    return candidates


def parse_action_json(raw_output: str) -> dict:
    for candidate in reversed(_extract_json_candidates(raw_output)):
        try:
            parsed = json.loads(candidate)
        except json.JSONDecodeError:
            continue
        if isinstance(parsed, dict) and "action" in parsed:
            return parsed

    fenced_json_matches = re.findall(r"```json\s*(\{.*?\})\s*```", raw_output, flags=re.S)
    for payload in reversed(fenced_json_matches):
        try:
            parsed = json.loads(payload)
        except json.JSONDecodeError:
            continue
        if isinstance(parsed, dict) and "action" in parsed:
            return parsed

    raise ValueError(
        "Could not parse action JSON from swift infer output. "
        "Ensure the model outputs a JSON object containing an 'action' field."
    )


def run_swift_infer(
    *,
    image: Path,
    instruction: str,
    model: str,
    adapter: str | None,
    infer_backend: str,
    max_new_tokens: int,
    temperature: float,
) -> dict:
    if not image.exists():
        raise FileNotFoundError(f"image not found: {image}")

    cmd = build_swift_infer_command(
        model=model,
        adapter=adapter,
        infer_backend=infer_backend,
        max_new_tokens=max_new_tokens,
        temperature=temperature,
    )
    prompt = "<image>" + instruction.strip() + "\n" + str(image.resolve()) + "\n"
    proc = subprocess.run(
        cmd,
        check=False,
        text=True,
        input=prompt,
        capture_output=True,
    )
    combined = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()
    if proc.returncode != 0:
        raise RuntimeError(
            "swift infer failed with code "
            f"{proc.returncode}. Command: {' '.join(cmd)}. Output:\n{combined}"
        )
    return parse_action_json(combined)


def infer_action(
    *,
    image: Path,
    instruction: str,
    model: str,
    adapter: str | None,
    infer_backend: str,
    max_new_tokens: int,
    temperature: float,
    force_dummy: bool,
) -> dict:
    if force_dummy:
        return dummy_infer(image, instruction)
    return run_swift_infer(
        image=image,
        instruction=instruction,
        model=model,
        adapter=adapter,
        infer_backend=infer_backend,
        max_new_tokens=max_new_tokens,
        temperature=temperature,
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run local inference for Android GUI Agent"
    )
    parser.add_argument("--model", default="Qwen/Qwen2.5-VL-3B-Instruct")
    parser.add_argument(
        "--adapter",
        default=None,
        help="LoRA adapter checkpoint directory, e.g. output/train_24gb/checkpoint-xxx",
    )
    parser.add_argument("--image", required=True, type=Path)
    parser.add_argument("--instruction", required=True)
    parser.add_argument("--output", default="output.json", type=Path)
    parser.add_argument("--infer-backend", default="pt")
    parser.add_argument("--max-new-tokens", type=int, default=512)
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument(
        "--dummy",
        action="store_true",
        help="Use built-in dummy inference instead of ms-swift",
    )
    args = parser.parse_args()

    try:
        result = infer_action(
            image=args.image,
            instruction=args.instruction,
            model=args.model,
            adapter=args.adapter,
            infer_backend=args.infer_backend,
            max_new_tokens=args.max_new_tokens,
            temperature=args.temperature,
            force_dummy=args.dummy,
        )
    except Exception as exc:  # pragma: no cover - covered via return code checks
        print(f"inference failed: {exc}")
        return 2

    args.output.write_text(json.dumps(result, ensure_ascii=True), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
