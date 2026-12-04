"""Verify an installed on-demand pilot on a fresh Android 17 test instance."""
import argparse
import json
import re
import subprocess
import time
import xml.etree.ElementTree as ET
from pathlib import Path


PACKAGE = "vn.nhom9.baotri"
ACTIVITY = f"{PACKAGE}/.MainActivity"
UI_DUMP = "/sdcard/nhom9-pilot-ui.xml"
DELIVERY_EVENTS = ("manual_tap", "manual_request", "manual_installed", "manual_ready")


class Device:
    def __init__(self, adb: str, serial: str):
        self.command = [adb, "-s", serial]

    def adb(self, *args: str, timeout: float = 25) -> str:
        return subprocess.run(
            [*self.command, *args], check=True, capture_output=True,
            encoding="utf-8", errors="replace", timeout=timeout,
        ).stdout.strip()

    def ui(self) -> list[ET.Element]:
        self.adb("shell", "uiautomator", "dump", UI_DUMP)
        return list(ET.fromstring(self.adb("exec-out", "cat", UI_DUMP)).iter("node"))

    def find(self, label: str, timeout: float = 30, *, description_prefix: str = "") -> ET.Element:
        end = time.monotonic() + timeout
        recent = []
        last_error = None
        while time.monotonic() < end:
            try:
                nodes = self.ui()
                recent = [node.get("text", "") for node in nodes if node.get("text")]
                for node in nodes:
                    description = node.get("content-desc", "")
                    if label in (node.get("text"), description) or (
                        description_prefix and description.startswith(description_prefix)
                    ):
                        return node
            except subprocess.CalledProcessError as error:
                last_error = (error.stderr or error.stdout or str(error)).strip()
            except (subprocess.SubprocessError, ET.ParseError) as error:
                last_error = str(error)
            time.sleep(0.4)
        raise RuntimeError(f"Missing {label!r}. Last screen labels: {recent}. Last ADB error: {last_error}")

    def tap_node(self, node: ET.Element) -> None:
        x0, y0, x1, y1 = map(int, re.findall(r"\d+", node.get("bounds", "")))
        self.adb("shell", "input", "tap", str((x0 + x1) // 2), str((y0 + y1) // 2))

    def tap(self, label: str) -> None:
        self.tap_node(self.find(label))

    def start(self) -> None:
        self.adb("shell", "am", "start", "-W", "-n", ACTIVITY, timeout=55)

    def delivery_log(self) -> str:
        pid = self.adb("shell", "pidof", "-s", PACKAGE)
        return self.adb("logcat", "-d", "-s", f"--pid={pid}", "Nhom9Delivery:I", "*:S")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--adb", required=True)
    parser.add_argument("--serial", required=True)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--delivery-only", action="store_true")
    args = parser.parse_args()

    device = Device(args.adb, args.serial)
    release = device.adb("shell", "getprop", "ro.build.version.release")
    api = device.adb("shell", "getprop", "ro.build.version.sdk")
    if release != "17" or api != "37":
        raise RuntimeError(f"Expected Android 17/API 37, got Android {release}/API {api}")

    device.start()
    device.tap("Bơm tuần hoàn")
    device.find("0/3 mục")
    if args.delivery_only:
        checklist_count = "0/3 mục"
    else:
        device.tap("Vỏ bơm và điểm gá")
        device.find("1/3 mục")
        device.tap("Lưu bản nháp")
        device.find("Đã lưu bản nháp")

        device.adb("shell", "am", "force-stop", PACKAGE)
        device.start()
        device.tap("Lịch sử ca")
        device.find("Bản nháp")
        device.tap("Bơm tuần hoàn")
        checklist_count = "1/3 mục"
        device.find(checklist_count)
        print("PASS: saved checklist restored after process restart", flush=True)

    device.tap("Mở tài liệu")
    device.find("Hồ sơ bơm tuần hoàn", timeout=90)
    device.adb("shell", "input", "keyevent", "KEYCODE_BACK")
    device.find(checklist_count)
    device.tap("Mở tài liệu")
    device.find("Hồ sơ bơm tuần hoàn")

    if not args.delivery_only:
        device.adb("shell", "input", "keyevent", "KEYCODE_BACK")
        device.tap("Chỉ báo trạng thái")
        device.tap("Ghi nhận tình trạng thiết bị")
        device.find("3/3 mục")
        device.tap("Hoàn tất ca")
        device.find("Đã hoàn tất ca")
        device.adb("shell", "input", "keyevent", "KEYCODE_BACK")
        device.find("Hoàn tất")

    log = device.delivery_log()
    events = re.findall(r"event=(\w+)", log)
    offset = 0
    for expected in (*DELIVERY_EVENTS, "manual_tap", "manual_already_installed", "manual_ready"):
        if expected not in events[offset:]:
            raise RuntimeError(f"Missing ordered event {expected!r} in {events!r}")
        offset = events.index(expected, offset) + 1
    if events.count("manual_request") != 1:
        raise RuntimeError(f"Expected exactly one install request, got {events!r}")

    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "android17-delivery.log").write_text(log + "\n", encoding="utf-8")
    summary = {
        "android_release": release,
        "android_api": int(api),
        "device_model": device.adb("shell", "getprop", "ro.product.model"),
        "draft_preserved_after_process_restart": None if args.delivery_only else True,
        "completed_case_in_history": None if args.delivery_only else True,
        "first_open_installed_split": True,
        "second_open_reused_split": True,
        "source": "bundletool local testing",
    }
    (args.output / "android17-smoke.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
