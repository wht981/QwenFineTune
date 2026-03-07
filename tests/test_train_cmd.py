from pathlib import Path

import yaml

from android_gui_agent.training import train


def test_train_dry_run_builds_command(tmp_path: Path, monkeypatch) -> None:
    cfg = tmp_path / "cfg.yaml"
    cfg.write_text(
        yaml.safe_dump(
            {
                "model": "Qwen/Qwen2.5-VL-3B-Instruct",
                "train_type": "lora",
                "lora_rank": 32,
                "lora_alpha": 64,
                "target_modules": "all-linear",
                "output_dir": "output/test",
            }
        ),
        encoding="utf-8",
    )
    data = tmp_path / "data.jsonl"
    data.write_text("{}\n", encoding="utf-8")

    captured: dict[str, list[str]] = {}

    class Fake:
        returncode = 0

    def fake_run(*args, **kwargs):
        captured["cmd"] = args[0]
        captured["check"] = kwargs.get("check")
        return Fake()

    monkeypatch.setattr(train.shutil, "which", lambda _: "swift")
    monkeypatch.setattr(train.subprocess, "run", fake_run)
    monkeypatch.setattr(
        "sys.argv",
        [
            "train.py",
            "--config",
            str(cfg),
            "--data",
            str(data),
            "--max_steps",
            "1",
            "--dry-run",
            "--dataset-limit",
            "5",
        ],
    )

    assert train.main() == 0
    cmd = captured["cmd"]
    assert captured["check"] is False
    assert ("swift" in cmd) or ("swift.cli.sft" in cmd)
    assert "--eval_strategy" in cmd
    assert any(arg.endswith("#5") for arg in cmd)


def test_train_returns_helpful_error_when_swift_missing(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    cfg = tmp_path / "cfg.yaml"
    cfg.write_text(
        yaml.safe_dump(
            {
                "model": "Qwen/Qwen2.5-VL-3B-Instruct",
                "train_type": "lora",
                "lora_rank": 32,
                "lora_alpha": 64,
                "target_modules": "all-linear",
                "output_dir": "output/test",
            }
        ),
        encoding="utf-8",
    )
    data = tmp_path / "data.jsonl"
    data.write_text("{}\n", encoding="utf-8")

    monkeypatch.setattr(train.shutil, "which", lambda _: None)
    monkeypatch.setattr(train.importlib.util, "find_spec", lambda _: None)
    monkeypatch.setattr(
        "sys.argv",
        [
            "train.py",
            "--config",
            str(cfg),
            "--data",
            str(data),
            "--max_steps",
            "1",
            "--dry-run",
        ],
    )

    assert train.main() == 2
    out = capsys.readouterr().out
    assert "ms-swift CLI not found" in out
