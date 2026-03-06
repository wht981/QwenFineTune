import json
from pathlib import Path

from scripts.split_dataset import main


def test_split_dataset_deterministic(tmp_path: Path, monkeypatch) -> None:
    src = tmp_path / "data.jsonl"
    rows = []
    for i in range(20):
        rows.append(
            {
                "messages": [
                    {"role": "system", "content": "x"},
                    {"role": "user", "content": "<image>\\nTask: x"},
                    {"role": "assistant", "content": '{"action":"click","x":1,"y":1}'},
                ],
                "images": [f"img_{i}.png"],
            }
        )
    src.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")

    out = tmp_path / "splits"
    monkeypatch.setattr(
        "sys.argv",
        [
            "split_dataset.py",
            "--input",
            str(src),
            "--output-dir",
            str(out),
            "--seed",
            "42",
        ],
    )
    assert main() == 0
    assert (out / "train.jsonl").exists()
    assert (out / "val.jsonl").exists()
    assert (out / "test.jsonl").exists()
    m = json.loads((out / "splits.json").read_text(encoding="utf-8"))
    assert sum(m["counts"].values()) == 20
