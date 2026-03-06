import json
from pathlib import Path

from android_gui_agent.data_collection.recorder import EpisodeRecorder


def test_episode_recorder_roundtrip(tmp_path: Path) -> None:
    rec = EpisodeRecorder(output_dir=tmp_path)
    out = rec.start_episode("demo_task")
    rec.add_step(
        screenshot_path="android_gui_agent/data/raw/sample.jpg",
        instruction="Open settings",
        action={"action": "click", "x": 500, "y": 200},
        reward=1.0,
        done=False,
    )
    rec.end_episode()

    lines = out.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1
    row = json.loads(lines[0])
    assert row["instruction"] == "Open settings"
    assert row["action"]["action"] == "click"
