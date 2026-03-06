import json
from pathlib import Path

from android_gui_agent.evaluation.grounding import main


def test_grounding_cli(tmp_path: Path, monkeypatch) -> None:
    preds = tmp_path / "pred.json"
    gts = tmp_path / "gt.json"
    out = tmp_path / "out.json"
    preds.write_text(json.dumps([{"x": 100, "y": 100}]), encoding="utf-8")
    gts.write_text(json.dumps([{"x": 100, "y": 100}]), encoding="utf-8")

    monkeypatch.setattr(
        "sys.argv",
        [
            "grounding.py",
            "--predictions",
            str(preds),
            "--ground_truth",
            str(gts),
            "--output",
            str(out),
        ],
    )
    assert main() == 0
    result = json.loads(out.read_text(encoding="utf-8"))
    assert result["distance_50px_accuracy"] == 1.0
