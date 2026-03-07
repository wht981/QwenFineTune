from __future__ import annotations

import argparse
import json
import subprocess
import time
from pathlib import Path

from android_gui_agent.dataset.action_space import ActionType, denormalize_coordinate
from android_gui_agent.inference.infer import infer_action


def _adb_prefix(device: str | None) -> list[str]:
    cmd = ["adb"]
    if device:
        cmd.extend(["-s", device])
    return cmd


def _run_adb(device: str | None, args: list[str], *, text: bool = True, capture_output: bool = True) -> subprocess.CompletedProcess:
    cmd = _adb_prefix(device) + args
    return subprocess.run(cmd, check=False, text=text, capture_output=capture_output)


def _run_adb_checked(device: str | None, args: list[str]) -> None:
    proc = _run_adb(device, args)
    if proc.returncode != 0:
        raise RuntimeError(
            f"adb command failed ({proc.returncode}): {' '.join(_adb_prefix(device) + args)}\n"
            f"stdout: {(proc.stdout or '').strip()}\n"
            f"stderr: {(proc.stderr or '').strip()}"
        )


def get_screen_size(device: str | None) -> tuple[int, int]:
    proc = _run_adb(device, ["shell", "wm", "size"])
    if proc.returncode != 0:
        raise RuntimeError(f"cannot query screen size: {(proc.stderr or '').strip()}")
    out = proc.stdout or ""
    tokens = out.replace("\r", " ").replace("\n", " ").split()
    for token in tokens:
        if "x" not in token:
            continue
        left, right = token.split("x", maxsplit=1)
        if left.isdigit() and right.isdigit():
            return int(left), int(right)
    raise RuntimeError(f"failed to parse screen size from adb output: {out.strip()}")


def capture_screenshot(device: str | None, save_path: Path) -> Path:
    save_path.parent.mkdir(parents=True, exist_ok=True)
    with save_path.open("wb") as fh:
        cmd = _adb_prefix(device) + ["exec-out", "screencap", "-p"]
        proc = subprocess.run(cmd, check=False, stdout=fh, stderr=subprocess.PIPE)
    if proc.returncode != 0:
        stderr = proc.stderr.decode("utf-8", errors="ignore") if proc.stderr else ""
        raise RuntimeError(f"screenshot failed: {stderr.strip()}")
    return save_path


def _normalize_text_for_adb_input(text: str) -> str:
    return text.strip().replace(" ", "%s")


def execute_action(
    *,
    device: str | None,
    action_payload: dict,
    screen_width: int,
    screen_height: int,
    long_press_ms: int,
    swipe_ms: int,
) -> None:
    action = str(action_payload.get("action", "")).strip()
    if action == ActionType.CLICK.value:
        x = action_payload.get("x")
        y = action_payload.get("y")
        if x is None or y is None:
            raise ValueError("click requires x and y")
        px = denormalize_coordinate(int(x), screen_width)
        py = denormalize_coordinate(int(y), screen_height)
        _run_adb_checked(device, ["shell", "input", "tap", str(px), str(py)])
        return

    if action == ActionType.LONG_PRESS.value:
        x = action_payload.get("x")
        y = action_payload.get("y")
        if x is None or y is None:
            raise ValueError("long_press requires x and y")
        px = denormalize_coordinate(int(x), screen_width)
        py = denormalize_coordinate(int(y), screen_height)
        _run_adb_checked(
            device,
            ["shell", "input", "swipe", str(px), str(py), str(px), str(py), str(long_press_ms)],
        )
        return

    if action == ActionType.SCROLL.value:
        direction = str(action_payload.get("direction", "")).strip().lower()
        if direction not in {"up", "down", "left", "right"}:
            raise ValueError("scroll requires direction in {up,down,left,right}")
        cx = screen_width // 2
        cy = screen_height // 2
        dx = max(80, screen_width // 3)
        dy = max(80, screen_height // 3)
        if direction == "up":
            start_x, start_y, end_x, end_y = cx, cy + dy, cx, cy - dy
        elif direction == "down":
            start_x, start_y, end_x, end_y = cx, cy - dy, cx, cy + dy
        elif direction == "left":
            start_x, start_y, end_x, end_y = cx + dx, cy, cx - dx, cy
        else:
            start_x, start_y, end_x, end_y = cx - dx, cy, cx + dx, cy
        _run_adb_checked(
            device,
            [
                "shell",
                "input",
                "swipe",
                str(start_x),
                str(start_y),
                str(end_x),
                str(end_y),
                str(swipe_ms),
            ],
        )
        return

    if action == ActionType.INPUT_TEXT.value:
        text = str(action_payload.get("text", ""))
        if not text.strip():
            raise ValueError("input_text requires non-empty text")
        _run_adb_checked(device, ["shell", "input", "text", _normalize_text_for_adb_input(text)])
        return

    if action == ActionType.NAVIGATE_BACK.value:
        _run_adb_checked(device, ["shell", "input", "keyevent", "4"])
        return

    raise ValueError(f"unsupported action: {action}")


def run_episode(
    *,
    prompt: str,
    model: str,
    adapter: str | None,
    infer_backend: str,
    max_new_tokens: int,
    temperature: float,
    use_dummy: bool,
    device: str | None,
    max_steps: int,
    interval_seconds: float,
    output_dir: Path,
    long_press_ms: int,
    swipe_ms: int,
) -> int:
    if not prompt.strip():
        raise ValueError("prompt must be non-empty")
    width, height = get_screen_size(device)
    print(f"[emulator_agent] screen={width}x{height}")
    for step in range(1, max_steps + 1):
        image_path = capture_screenshot(device, output_dir / f"step_{step:03d}.png")
        action = infer_action(
            image=image_path,
            instruction=prompt,
            model=model,
            adapter=adapter,
            infer_backend=infer_backend,
            max_new_tokens=max_new_tokens,
            temperature=temperature,
            force_dummy=use_dummy,
        )
        print(f"[emulator_agent] step={step} action={json.dumps(action, ensure_ascii=True)}")
        execute_action(
            device=device,
            action_payload=action,
            screen_width=width,
            screen_height=height,
            long_press_ms=long_press_ms,
            swipe_ms=swipe_ms,
        )
        if interval_seconds > 0 and step < max_steps:
            time.sleep(interval_seconds)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run prompt-driven Android emulator control loop"
    )
    parser.add_argument("--prompt", default=None, help="Task prompt to execute")
    parser.add_argument("--model", default="Qwen/Qwen2.5-VL-3B-Instruct")
    parser.add_argument(
        "--adapter",
        default=None,
        help="LoRA adapter checkpoint path, e.g. output/train_24gb/checkpoint-200",
    )
    parser.add_argument("--infer-backend", default="pt")
    parser.add_argument("--max-new-tokens", type=int, default=512)
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--dummy", action="store_true")
    parser.add_argument("--device", default=None, help="adb serial, optional")
    parser.add_argument("--max-steps", type=int, default=8)
    parser.add_argument("--interval-seconds", type=float, default=1.0)
    parser.add_argument("--output-dir", type=Path, default=Path("reports/emulator_agent"))
    parser.add_argument("--long-press-ms", type=int, default=700)
    parser.add_argument("--swipe-ms", type=int, default=350)
    args = parser.parse_args()

    prompt = (args.prompt or "").strip()
    if not prompt:
        try:
            prompt = input("prompt> ").strip()
        except EOFError:
            prompt = ""
    if not prompt:
        print("[emulator_agent] empty prompt, nothing to do")
        return 1

    try:
        return run_episode(
            prompt=prompt,
            model=args.model,
            adapter=args.adapter,
            infer_backend=args.infer_backend,
            max_new_tokens=args.max_new_tokens,
            temperature=args.temperature,
            use_dummy=args.dummy,
            device=args.device,
            max_steps=args.max_steps,
            interval_seconds=args.interval_seconds,
            output_dir=args.output_dir,
            long_press_ms=args.long_press_ms,
            swipe_ms=args.swipe_ms,
        )
    except Exception as exc:  # pragma: no cover
        print(f"[emulator_agent] failed: {exc}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
