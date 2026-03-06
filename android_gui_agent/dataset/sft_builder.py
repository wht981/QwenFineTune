from __future__ import annotations

import json
from pathlib import Path


def trajectory_jsonl_to_sft(input_path: Path, output_path: Path) -> int:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with (
        input_path.open("r", encoding="utf-8") as src,
        output_path.open("w", encoding="utf-8") as dst,
    ):
        for line in src:
            line = line.strip()
            if not line:
                continue
            step = json.loads(line)
            instruction = step["instruction"]
            screenshot = step["screenshot_path"]
            action = step["action"]
            record = {
                "messages": [
                    {
                        "role": "system",
                        "content": "You are an Android GUI Agent. Return JSON action only.",
                    },
                    {"role": "user", "content": f"<image>\nTask: {instruction}"},
                    {
                        "role": "assistant",
                        "content": json.dumps(
                            action, ensure_ascii=True, separators=(",", ":")
                        ),
                    },
                ],
                "images": [screenshot],
            }
            dst.write(json.dumps(record, ensure_ascii=True) + "\n")
            count += 1
    return count
