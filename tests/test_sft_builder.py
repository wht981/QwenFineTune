import json
from pathlib import Path

from android_gui_agent.dataset.sft_builder import trajectory_jsonl_to_sft


def test_sft_builder(tmp_path: Path) -> None:
    src = tmp_path / "traj.jsonl"
    dst = tmp_path / "sft.jsonl"
    src.write_text(
        json.dumps(
            {
                "instruction": "Open settings",
                "screenshot_path": "android_gui_agent/data/raw/1.jpg",
                "action": {"action": "click", "x": 500, "y": 100},
            }
        )
        + "\n",
        encoding="utf-8",
    )
    n = trajectory_jsonl_to_sft(src, dst)
    assert n == 1
    row = json.loads(dst.read_text(encoding="utf-8").strip())
    assert row["messages"][1]["content"].startswith("<image>")
