import json
from pathlib import Path

from android_gui_agent.data_collection.annotate import main


def test_annotate_generates_rows(tmp_path: Path, monkeypatch) -> None:
    out = tmp_path / "ann.jsonl"
    monkeypatch.setattr(
        "sys.argv",
        [
            "annotate.py",
            "--task",
            "ContactsAddContact",
            "--output",
            str(out),
            "--num_samples",
            "3",
        ],
    )
    assert main() == 0
    rows = [
        json.loads(x) for x in out.read_text(encoding="utf-8").splitlines() if x.strip()
    ]
    assert len(rows) == 3
    assert rows[0]["messages"][1]["content"].startswith("<image>")
