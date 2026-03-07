from pathlib import Path

from android_gui_agent.inference import emulator_agent


def test_get_screen_size_parses_wm_output(monkeypatch) -> None:
    class P:
        returncode = 0
        stdout = "Physical size: 1080x2400\n"
        stderr = ""

    monkeypatch.setattr(emulator_agent, "_run_adb", lambda *args, **kwargs: P())
    assert emulator_agent.get_screen_size(None) == (1080, 2400)


def test_execute_click_runs_tap_with_denormalized_coordinates(monkeypatch) -> None:
    called: dict[str, list[str]] = {}

    def fake_run_checked(device, args):
        called["args"] = args

    monkeypatch.setattr(emulator_agent, "_run_adb_checked", fake_run_checked)
    emulator_agent.execute_action(
        device=None,
        action_payload={"action": "click", "x": 500, "y": 250},
        screen_width=1080,
        screen_height=2400,
        long_press_ms=700,
        swipe_ms=350,
    )
    assert called["args"] == ["shell", "input", "tap", "540", "600"]


def test_execute_scroll_runs_swipe(monkeypatch) -> None:
    called: dict[str, list[str]] = {}

    def fake_run_checked(device, args):
        called["args"] = args

    monkeypatch.setattr(emulator_agent, "_run_adb_checked", fake_run_checked)
    emulator_agent.execute_action(
        device=None,
        action_payload={"action": "scroll", "direction": "down"},
        screen_width=1080,
        screen_height=2400,
        long_press_ms=700,
        swipe_ms=300,
    )
    assert called["args"][0:3] == ["shell", "input", "swipe"]
    assert called["args"][-1] == "300"


def test_run_episode_calls_infer_and_execute(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(emulator_agent, "get_screen_size", lambda device: (1080, 2400))

    def fake_capture(device, save_path):
        save_path.write_bytes(b"PNG")
        return save_path

    monkeypatch.setattr(emulator_agent, "capture_screenshot", fake_capture)
    monkeypatch.setattr(
        emulator_agent,
        "infer_action",
        lambda **kwargs: {"action": "navigate_back"},
    )
    called = {"count": 0}

    def fake_execute(**kwargs):
        called["count"] += 1

    monkeypatch.setattr(emulator_agent, "execute_action", fake_execute)
    code = emulator_agent.run_episode(
        prompt="go back",
        model="Qwen/Qwen2.5-VL-3B-Instruct",
        adapter="output/train_24gb/checkpoint-1",
        infer_backend="pt",
        max_new_tokens=128,
        temperature=0.0,
        use_dummy=False,
        device=None,
        max_steps=2,
        interval_seconds=0.0,
        output_dir=tmp_path,
        long_press_ms=700,
        swipe_ms=350,
    )
    assert code == 0
    assert called["count"] == 2
