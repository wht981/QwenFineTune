from pathlib import Path

from android_gui_agent.data_collection import screenshot


def test_capture_invokes_adb(tmp_path: Path, monkeypatch) -> None:
    called = {}

    def fake_run(cmd, stdout, check):
        called["cmd"] = cmd
        stdout.write(b"PNG")

        class R:  # noqa: D401
            pass

        return R()

    monkeypatch.setattr(screenshot.subprocess, "run", fake_run)
    out = screenshot.capture(tmp_path / "x.png")
    assert out.exists()
    assert called["cmd"] == ["adb", "exec-out", "screencap", "-p"]
