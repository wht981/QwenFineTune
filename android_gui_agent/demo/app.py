from __future__ import annotations

import argparse
import json
import os
import tempfile
from pathlib import Path

import gradio as gr

from android_gui_agent.inference.infer import infer_action


def _to_temp_image(image_obj) -> Path:
    if image_obj is None:
        raise ValueError("image is required")
    tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    tmp_path = Path(tmp.name)
    tmp.close()
    image_obj.save(tmp_path)
    return tmp_path


def build_predictor(
    *,
    model: str,
    adapter: str | None,
    infer_backend: str,
    max_new_tokens: int,
    temperature: float,
    use_dummy: bool,
):
    def predict(image_obj, instruction: str) -> str:
        if not (instruction or "").strip():
            return '{"error":"instruction is required"}'

        tmp_image_path = _to_temp_image(image_obj)
        try:
            result = infer_action(
                image=tmp_image_path,
                instruction=instruction,
                model=model,
                adapter=adapter,
                infer_backend=infer_backend,
                max_new_tokens=max_new_tokens,
                temperature=temperature,
                force_dummy=use_dummy,
            )
            return json.dumps(result, ensure_ascii=True)
        except Exception as exc:
            return json.dumps({"error": str(exc)}, ensure_ascii=True)
        finally:
            try:
                tmp_image_path.unlink(missing_ok=True)
            except Exception:
                pass

    return predict


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Android GUI Agent Gradio demo")
    parser.add_argument("--model", default=os.getenv("ANDROID_GUI_AGENT_MODEL", "Qwen/Qwen2.5-VL-3B-Instruct"))
    parser.add_argument(
        "--adapter",
        default=os.getenv("ANDROID_GUI_AGENT_ADAPTER"),
        help="LoRA adapter checkpoint path, e.g. output/train_24gb/checkpoint-xxx",
    )
    parser.add_argument("--infer-backend", default=os.getenv("ANDROID_GUI_AGENT_INFER_BACKEND", "pt"))
    parser.add_argument("--max-new-tokens", type=int, default=int(os.getenv("ANDROID_GUI_AGENT_MAX_NEW_TOKENS", "512")))
    parser.add_argument("--temperature", type=float, default=float(os.getenv("ANDROID_GUI_AGENT_TEMPERATURE", "0")))
    parser.add_argument("--dummy", dest="dummy", action="store_true", help="Use dummy inference")
    parser.add_argument("--no-dummy", dest="dummy", action="store_false", help="Use real swift inference")
    parser.set_defaults(dummy=os.getenv("ANDROID_GUI_AGENT_DUMMY", "1") == "1")
    args = parser.parse_args()

    predict = build_predictor(
        model=args.model,
        adapter=args.adapter,
        infer_backend=args.infer_backend,
        max_new_tokens=args.max_new_tokens,
        temperature=args.temperature,
        use_dummy=args.dummy,
    )

    mode = "dummy" if args.dummy else "swift"
    header = f"# Android GUI Agent Demo ({mode} mode)"
    with gr.Blocks(title="Android GUI Agent Demo") as app:
        gr.Markdown(header)
        image = gr.Image(type="pil", label="Screenshot")
        instruction = gr.Textbox(label="Instruction")
        output = gr.Textbox(label="Predicted Action JSON")
        submit = gr.Button("Submit")
        submit.click(predict, inputs=[image, instruction], outputs=[output])
    app.launch(server_name="0.0.0.0", server_port=7860)


if __name__ == "__main__":
    main()
