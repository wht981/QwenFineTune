from __future__ import annotations

import subprocess
from pathlib import Path


def capture(save_path: str | Path) -> Path:
    out = Path(save_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("wb") as fh:
        subprocess.run(["adb", "exec-out", "screencap", "-p"], stdout=fh, check=True)
    return out
