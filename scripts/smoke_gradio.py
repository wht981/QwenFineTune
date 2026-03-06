from __future__ import annotations

import subprocess
import time
import importlib.util
import importlib
import urllib.request
from pathlib import Path


def _missing_dep(name: str, strict: bool) -> int:
    msg = f"[WARN] missing dependency: {name}. Install requirements for Gradio smoke test."
    print(msg)
    return 1 if strict else 0


def _wait_for_server(base_url: str, timeout_seconds: float) -> bool:
    deadline = time.time() + timeout_seconds
    config_url = f"{base_url}/config"
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(config_url, timeout=1.0) as resp:
                if resp.status == 200:
                    return True
        except Exception:
            time.sleep(0.5)
    return False


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Smoke test local Gradio app API")
    parser.add_argument(
        "--strict", action="store_true", help="Fail if dependencies are missing"
    )
    args = parser.parse_args()

    if importlib.util.find_spec("gradio") is None:
        return _missing_dep("gradio", args.strict)
    if importlib.util.find_spec("gradio_client") is None:
        return _missing_dep("gradio_client", args.strict)
    if importlib.util.find_spec("PIL") is None:
        return _missing_dep("Pillow", args.strict)

    base_url = "http://127.0.0.1:7860"
    proc = subprocess.Popen(["python", "-m", "android_gui_agent.demo.app"])
    try:
        if not _wait_for_server(base_url, timeout_seconds=30.0):
            print("Gradio app did not become ready within 30s")
            return 1
        client_mod = importlib.import_module("gradio_client")
        Client = getattr(client_mod, "Client")
        handle_file = getattr(client_mod, "handle_file")
        pil_image = importlib.import_module("PIL.Image")

        client = Client(base_url)
        api = client.view_api(print_info=False, return_format="dict")
        if "named_endpoints" not in api:
            print("named_endpoints not found")
            return 1
        tmp_img = Path("reports/smoke_input.png")
        tmp_img.parent.mkdir(parents=True, exist_ok=True)
        pil_image.new("RGB", (8, 8), color=(255, 255, 255)).save(tmp_img)
        # default unnamed endpoint for this app expects [image, instruction]
        _ = client.predict(handle_file(str(tmp_img)), "Open settings")
        print("Gradio API discovered")
        return 0
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    raise SystemExit(main())
