"""Verify first installs and reopens from a clean, all-on-demand local APK set."""
import argparse
import json
import re
from pathlib import Path

from smoke_android17 import PACKAGE, Device
from smoke_release_android17 import back, tap_feature


FEATURES = (
    ("diagnosis", "Mở chẩn đoán", "Chỉ báo thiết bị hiện cảnh báo?"),
    ("report", "Xuất PDF", "Lưu tệp PDF"),
)


def verify_feature(device: Device, module: str, button: str, ready_label: str) -> None:
    for _ in range(2):
        tap_feature(device, button)
        device.find(ready_label, timeout=90)
        back(device)
    print(f"Opened {module} twice", flush=True)


def validate_events(module: str, log: str, preinstalled: bool = False) -> dict:
    reopen = ("tap", "already_installed", "ready")
    first_open = reopen if preinstalled else ("tap", "request", "installed", "ready")
    expected = first_open + reopen
    events = re.findall(rf"\bevent={module}_(\w+) device=TB-01 time_ms=(\d+)", log)
    actual = tuple(name for name, _ in events)
    if actual != expected:
        raise RuntimeError(f"Expected {expected} for {module}, got {actual}")
    time = [int(value) for _, value in events]
    if time != sorted(time):
        raise RuntimeError(f"Event timestamps decreased for {module}")
    return {"first_open_ms": time[len(first_open) - 1] - time[0],
            "reopen_ms": time[-1] - time[len(first_open)], "install_requests": int(not preinstalled)}


def open_clean_case(device: Device) -> None:
    device.start()
    device.tap("Bơm tuần hoàn")
    try:
        device.find("0/3 mục", timeout=8)
    except RuntimeError:
        device.tap("Bơm tuần hoàn")
        device.find("0/3 mục")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--adb", required=True)
    parser.add_argument("--serial", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    device = Device(args.adb, args.serial)
    release = device.adb("shell", "getprop", "ro.build.version.release")
    api_level = device.adb("shell", "getprop", "ro.build.version.sdk")
    if (release, api_level) != ("17", "37"):
        parser.error("Android 17/API 37 is required")
    paths = device.adb("shell", "pm", "path", PACKAGE).splitlines()
    if not paths or paths[0] == "" or any(re.search(r"split_(manual|diagnosis|report)\.apk", path) for path in paths):
        parser.error("Install a clean base from the all-on-demand local APK set before running this test")

    open_clean_case(device)
    for module, button, ready_label in FEATURES:
        verify_feature(device, module, button, ready_label)

    log = device.delivery_log()
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "android17-delivery.log").write_text(log + "\n", encoding="utf-8")
    result = {
        "android_release": release,
        "android_api": int(api_level),
        "source": "bundletool local testing",
        "features": {module: validate_events(module, log) for module, _, _ in FEATURES},
    }
    (args.output / "android17-smoke.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
