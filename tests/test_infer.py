import json
from pathlib import Path

from android_gui_agent.inference import infer


def test_build_swift_infer_command_with_adapter(monkeypatch) -> None:
    monkeypatch.setattr(infer, "resolve_swift_prefix", lambda: ["swift", "infer"])
    cmd = infer.build_swift_infer_command(
        model="Qwen/Qwen2.5-VL-3B-Instruct",
        adapter="output/train_24gb/checkpoint-123",
        infer_backend="pt",
        max_new_tokens=256,
        temperature=0.0,
    )
    assert cmd[:2] == ["swift", "infer"]
    assert "--model" in cmd
    assert "--adapters" in cmd
    assert "output/train_24gb/checkpoint-123" in cmd


def test_parse_action_json_from_mixed_output() -> None:
    raw = "prefix logs\n{\"ignored\":1}\n```json\n{\"action\":\"click\",\"x\":111,\"y\":222}\n```"
    out = infer.parse_action_json(raw)
    assert out["action"] == "click"
    assert out["x"] == 111


def test_run_swift_infer_success(tmp_path: Path, monkeypatch) -> None:
    image = tmp_path / "x.png"
    image.write_bytes(b"fake")

    monkeypatch.setattr(infer, "build_swift_infer_command", lambda **_: ["swift", "infer"])

    class FakeProc:
        returncode = 0
        stdout = "{\"action\":\"scroll\",\"direction\":\"down\"}"
        stderr = ""

    def fake_run(*args, **kwargs):
        assert args[0] == ["swift", "infer"]
        assert kwargs["check"] is False
        assert kwargs["capture_output"] is True
        assert "<image>" in kwargs["input"]
        return FakeProc()

    monkeypatch.setattr(infer.subprocess, "run", fake_run)
    out = infer.run_swift_infer(
        image=image,
        instruction="Scroll down",
        model="Qwen/Qwen2.5-VL-3B-Instruct",
        adapter="output/train_24gb/checkpoint-1",
        infer_backend="pt",
        max_new_tokens=128,
        temperature=0.0,
    )
    assert out["action"] == "scroll"


def test_dummy_infer_click() -> None:
    out = infer.dummy_infer(Path("x.png"), "Open settings")
    assert out["action"] == "click"
    assert 0 <= out["x"] <= 1000


def test_dummy_infer_scroll() -> None:
    out = infer.dummy_infer(Path("x.png"), "Scroll down")
    assert out["action"] == "scroll"


def test_main_dummy_mode_writes_output(tmp_path: Path, monkeypatch) -> None:
    image = tmp_path / "x.png"
    image.write_bytes(b"fake")
    out_file = tmp_path / "out.json"
    monkeypatch.setattr(
        "sys.argv",
        [
            "infer.py",
            "--image",
            str(image),
            "--instruction",
            "Open settings",
            "--output",
            str(out_file),
            "--dummy",
        ],
    )
    assert infer.main() == 0
    payload = json.loads(out_file.read_text(encoding="utf-8"))
    assert payload["action"] == "click"
