from pathlib import Path

from android_gui_agent.data_collection import screenshot


def test_capture_invokes_adb(tmp_path: Path, monkeypatch) -> None:
    called = {}

    def fake_run(*args, **kwargs):
        called["cmd"] = args[0]
        called["check"] = kwargs.get("check")
        out = kwargs.get("stdout")
        if out is not None:
            out.write(b"PNG")

        class R:  # noqa: D401
            pass

        return R()

    monkeypatch.setattr(screenshot.subprocess, "run", fake_run)
    out = screenshot.capture(tmp_path / "x.png")
    assert out.exists()
    assert called["check"] is True
    assert called["cmd"] == ["adb", "exec-out", "screencap", "-p"]
