from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

def guess_columns(columns: list[str]) -> tuple[str, str, str] | None:
    lower = {c.lower(): c for c in columns}
    img_col = None
    text_col = None
    bbox_col = None
    for key in ["image", "image_path", "img", "image_file", "path"]:
        if key in lower:
            img_col = lower[key]
            break
    for key in ["text", "instruction", "query", "utterance", "prompt"]:
        if key in lower:
            text_col = lower[key]
            break
    for key in ["bbox", "box", "bounding_box", "target_box"]:
        if key in lower:
            bbox_col = lower[key]
            break
    if img_col and text_col and bbox_col:
        return img_col, text_col, bbox_col
    return None


def get_image_path(img_val: object) -> str | None:
    if isinstance(img_val, dict) and "path" in img_val:
        return str(img_val["path"])
    return None


def bbox_to_click(bbox: list[float] | list[int]) -> tuple[int, int]:
    if len(bbox) < 4:
        raise ValueError("bbox needs 4 values")
    x1, y1, x2, y2 = bbox[:4]
    cx = (x1 + x2) / 2
    cy = (y1 + y2) / 2
    # ScreenSpot often stores normalized bbox in [0, 1].
    if max(abs(x1), abs(y1), abs(x2), abs(y2)) <= 1.5:
        return int(round(max(0.0, min(cx, 1.0)) * 1000)), int(
            round(max(0.0, min(cy, 1.0)) * 1000)
        )
    return int(cx), int(cy)


def make_record(img_path: str, instruction: str, action: dict) -> dict:
    return {
        "messages": [
            {
                "role": "system",
                "content": "You are an Android GUI Agent. Return JSON action only.",
            },
            {"role": "user", "content": f"<image>\nTask: {instruction}"},
            {"role": "assistant", "content": json.dumps(action, separators=(",", ":"))},
        ],
        "images": [img_path],
    }


def to_portable_path(path: Path) -> str:
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def write_image_from_bytes(output_dir: Path, image_name: str, data: bytes) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    out = output_dir / image_name
    if not out.exists():
        out.write_bytes(data)
    return out


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Prepare ScreenSpot parquet into SFT JSONL (fast path)"
    )
    parser.add_argument("--input", required=True, type=Path, help="Parquet directory")
    parser.add_argument("--output", required=True, type=Path, help="Output JSONL file")
    parser.add_argument("--max-samples", type=int, default=200)
    parser.add_argument("--image-root", type=Path, required=True)
    args = parser.parse_args()

    import pyarrow.dataset as ds
    from android_gui_agent.dataset.action_space import normalize_coordinate

    for parquet in sorted(args.input.glob("*.parquet")):
        with parquet.open("rb") as fh:
            head = fh.read(64)
        if head.startswith(b"version https://git-lfs.github.com/spec/v1"):
            raise SystemExit(
                "Parquet files are Git LFS pointers. Run: git -C data/open/raw/screenspot lfs pull"
            )

    parquet_files = sorted(args.input.glob("*.parquet"))
    if not parquet_files:
        raise SystemExit("no parquet files found")

    dataset = ds.dataset([str(p) for p in parquet_files], format="parquet")
    cols = guess_columns(list(dataset.schema.names))
    if not cols:
        raise SystemExit("cannot infer columns from parquet schema")
    img_col, text_col, bbox_col = cols

    out_rows = []
    scanner = dataset.scanner(columns=[img_col, text_col, bbox_col], batch_size=64)
    extracted_dir = args.image_root / "_extracted"

    for batch in scanner.to_batches():
        data = batch.to_pydict()
        for img_val, text_val, bbox_val in zip(
            data[img_col], data[text_col], data[bbox_col]
        ):
            if len(out_rows) >= args.max_samples:
                break
            rel_img = (get_image_path(img_val) or str(img_val)).replace("\\", "/")
            img_path = args.image_root / rel_img
            if not img_path.exists():
                if isinstance(img_val, dict) and img_val.get("bytes"):
                    img_path = write_image_from_bytes(
                        extracted_dir, Path(rel_img).name, img_val["bytes"]
                    )
                else:
                    continue
            bbox = bbox_val
            if isinstance(bbox, str):
                bbox = json.loads(bbox)
            x, y = bbox_to_click(list(bbox))
            if 0 <= x <= 1000 and 0 <= y <= 1000:
                action = {"action": "click", "x": x, "y": y}
            else:
                action = {
                    "action": "click",
                    "x": normalize_coordinate(x, 1080),
                    "y": normalize_coordinate(y, 1920),
                }
            out_rows.append(
                make_record(to_portable_path(img_path), str(text_val), action)
            )
        if len(out_rows) >= args.max_samples:
            break

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8") as fh:
        for row in out_rows:
            fh.write(json.dumps(row, ensure_ascii=True) + "\n")
    print(f"wrote {len(out_rows)} rows to {args.output}")
    if not out_rows:
        raise SystemExit("no rows written; check image_root and parquet schema")

    info_path = args.output.parent / "conversion_info.json"
    info_path.write_text(
        json.dumps(
            {
                "source": "ScreenSpot parquet",
                "input_dir": str(args.input),
                "image_root": str(args.image_root),
                "output": str(args.output),
                "max_samples": args.max_samples,
                "rows_written": len(out_rows),
            },
            ensure_ascii=True,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"wrote conversion info to {info_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
