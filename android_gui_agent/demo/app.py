from __future__ import annotations

import gradio as gr


def predict(_image, instruction: str):
    if "scroll" in (instruction or "").lower():
        return '{"action":"scroll","direction":"down"}'
    return '{"action":"click","x":500,"y":500}'


def main() -> None:
    with gr.Blocks(title="Android GUI Agent Demo") as app:
        gr.Markdown("# Android GUI Agent Demo")
        image = gr.Image(type="pil", label="Screenshot")
        instruction = gr.Textbox(label="Instruction")
        output = gr.Textbox(label="Predicted Action JSON")
        submit = gr.Button("Submit")
        submit.click(predict, inputs=[image, instruction], outputs=[output])
    app.launch(server_name="0.0.0.0", server_port=7860)


if __name__ == "__main__":
    main()
