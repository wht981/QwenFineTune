from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


@dataclass
class EpisodeRecorder:
    output_dir: Path
    episode_id: str | None = None
    step_id: int = 0
    _fh: Any = field(default=None, init=False, repr=False)

    def start_episode(self, task_name: str) -> Path:
        ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        self.episode_id = f"{task_name}_{ts}"
        self.step_id = 0
        self.output_dir.mkdir(parents=True, exist_ok=True)
        out = self.output_dir / f"{self.episode_id}.jsonl"
        self._fh = out.open("w", encoding="utf-8")
        return out

    def add_step(
        self,
        *,
        screenshot_path: str,
        instruction: str,
        action: dict,
        reward: float,
        done: bool,
    ) -> None:
        if not self._fh or not self.episode_id:
            raise RuntimeError("episode not started")
        self.step_id += 1
        record = {
            "episode_id": self.episode_id,
            "step_id": self.step_id,
            "instruction": instruction,
            "screenshot_path": screenshot_path,
            "action": action,
            "reward": reward,
            "done": done,
        }
        self._fh.write(json.dumps(record, ensure_ascii=True) + "\n")
        self._fh.flush()

    def end_episode(self) -> None:
        if self._fh:
            self._fh.close()
        self._fh = None
