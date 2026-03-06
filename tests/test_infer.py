from pathlib import Path

from android_gui_agent.inference.infer import dummy_infer


def test_dummy_infer_click() -> None:
    out = dummy_infer(Path("x.png"), "Open settings")
    assert out["action"] == "click"
    assert 0 <= out["x"] <= 1000


def test_dummy_infer_scroll() -> None:
    out = dummy_infer(Path("x.png"), "Scroll down")
    assert out["action"] == "scroll"
