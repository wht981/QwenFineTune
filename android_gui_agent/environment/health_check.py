from __future__ import annotations

import argparse
import socket
import subprocess
from dataclasses import dataclass


@dataclass(frozen=True)
class CheckResult:
    name: str
    ok: bool
    detail: str


def check_adb() -> CheckResult:
    try:
        proc = subprocess.run(
            ["adb", "devices"], capture_output=True, text=True, check=False
        )
    except FileNotFoundError:
        return CheckResult("adb", False, "adb command not found")

    lines = [line.strip() for line in proc.stdout.splitlines() if line.strip()]
    devices = (
        [line for line in lines[1:] if "\tdevice" in line] if len(lines) > 1 else []
    )
    if devices:
        return CheckResult("adb", True, f"devices: {', '.join(devices)}")
    return CheckResult("adb", False, "no connected emulator/device")


def check_grpc_port(host: str, port: int, timeout: float) -> CheckResult:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(timeout)
    try:
        sock.connect((host, port))
        return CheckResult("grpc", True, f"connected to {host}:{port}")
    except OSError as exc:
        return CheckResult("grpc", False, f"cannot connect to {host}:{port} ({exc})")
    finally:
        sock.close()


def main() -> int:
    parser = argparse.ArgumentParser(
        description="AndroidWorld environment health check"
    )
    parser.add_argument("--grpc-host", default="127.0.0.1")
    parser.add_argument("--grpc-port", type=int, default=8554)
    parser.add_argument("--timeout", type=float, default=1.0)
    parser.add_argument(
        "--soft-fail", action="store_true", help="Return 0 even if checks fail"
    )
    parser.add_argument(
        "--strict", action="store_true", help="Fail on any check error (default)"
    )
    args = parser.parse_args()

    results = [
        check_adb(),
        check_grpc_port(args.grpc_host, args.grpc_port, args.timeout),
    ]
    failed = [r for r in results if not r.ok]
    for r in results:
        mark = "OK" if r.ok else "FAIL"
        print(f"[{mark}] {r.name}: {r.detail}")
    if args.strict:
        args.soft_fail = False

    if failed and args.soft_fail:
        print("[WARN] health check failed but soft-fail enabled")
        return 0
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
