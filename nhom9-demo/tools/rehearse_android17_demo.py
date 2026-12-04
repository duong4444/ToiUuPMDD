"""Exercise offline, local-install failure/retry and repeated input on the Android 17 demo."""
import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path

from benchmark_android17 import device_info, read_events, screen
from build_delivery_matrix import BUNDLETOOL, OUTPUT, write_json
from smoke_android17 import PACKAGE, Device
from smoke_modules_android17 import open_clean_case
from smoke_policy_android17 import install_policy
from smoke_release_android17 import back, tap_feature


LOCAL_SPLITS = f"/sdcard/Android/data/{PACKAGE}/files/local_testing"


def capture(device, folder, name):
    result = subprocess.run([*device.command, "exec-out", "screencap", "-p"], check=True,
                            capture_output=True, timeout=20)
    if not result.stdout.startswith(b"\x89PNG\r\n\x1a\n"):
        raise RuntimeError(f"Invalid emulator screenshot {name}")
    (folder / f"{name}.png").write_bytes(result.stdout)


def wait_until(test, explanation, timeout=18):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if test():
            return
        time.sleep(0.15)
    raise RuntimeError(explanation)


def pid(device):
    return device.adb("shell", "pidof", "-s", PACKAGE)


def restore_history(device, status, progress):
    device.adb("shell", "am", "force-stop", PACKAGE)
    device.start()
    device.tap("Lịch sử ca")
    device.find(status)
    device.tap("Bơm tuần hoàn")
    device.find(progress)


def offline_demo(device, output):
    old = device.adb("shell", "settings", "get", "global", "airplane_mode_on")
    try:
        device.adb("shell", "cmd", "connectivity", "airplane-mode", "enable")
        wait_until(lambda: "Active default network: none" in device.adb("shell", "dumpsys", "connectivity"),
                   "AVD still has a default network in airplane mode")
        open_clean_case(device)
        controls = screen(device, "Vỏ bơm và điểm gá", "Chỉ báo trạng thái",
                          "Ghi nhận tình trạng thiết bị", "Hoàn tất ca")
        for label in ("Vỏ bơm và điểm gá", "Chỉ báo trạng thái", "Ghi nhận tình trạng thiết bị"):
            device.tap_node(controls[label])
        device.find("3/3 mục")
        device.tap_node(controls["Hoàn tất ca"])
        device.find("Đã hoàn tất ca")
        restore_history(device, "Hoàn tất", "3/3 mục")
        capture(device, output, "01-checklist-offline")
        process = pid(device)
        tap_feature(device, "Xuất PDF")
        device.find("Lưu tệp PDF")
        trace = [(event, tick) for m, event, tick in read_events(device, process) if m == "report"]
        if [event for event, _ in trace] != ["tap", "already_installed", "ready"]:
            raise RuntimeError(f"Offline PDF did not open as preinstalled: {trace}")
        capture(device, output, "02-pdf-install-time")
        return {"completed_checklist_restored": True, "default_network": "none",
                "preinstalled_pdf_opened": True, "pdf_trace": trace}
    finally:
        if old != "1":
            device.adb("shell", "cmd", "connectivity", "airplane-mode", "disable")


def begin_draft(device):
    device.adb("shell", "am", "force-stop", PACKAGE)
    open_clean_case(device)
    device.tap("Vỏ bơm và điểm gá")
    device.find("1/3 mục")
    device.tap("Lưu bản nháp")
    device.find("Đã lưu bản nháp")
    return pid(device)


def failure_demo(device, output):
    process = begin_draft(device)
    original = f"{LOCAL_SPLITS}/diagnosis-master.apk"
    withheld = f"{LOCAL_SPLITS}/diagnosis-master.apk.demo"
    device.adb("shell", "mv", original, withheld)
    try:
        tap_feature(device, "Mở chẩn đoán")
        controls = screen(device, "Thử lại", "1/3 mục")
        failure_text = next((s for s in controls if re.fullmatch(r"Cài đặt thất bại \(mã -?\d+\)\.", s)), "")
        if not failure_text:
            raise RuntimeError("Failure message did not show an install error code")
        capture(device, output, "03-loi-cai-chan-doan")
    finally:
        device.adb("shell", "mv", withheld, original)
    device.tap("Thử lại")
    device.find("Chỉ báo thiết bị hiện cảnh báo?", timeout=60)
    trace = [(event, t) for module, event, t in read_events(device, process) if module == "diagnosis"]
    expected = ["tap", "request", "failed", "tap", "request", "installed", "ready"]
    if [event for event, _ in trace] != expected:
        raise RuntimeError(f"Unexpected failed install and retry trace: {trace}")
    capture(device, output, "04-thu-lai-thanh-cong")
    back(device)
    device.find("1/3 mục")
    return {"fault": "withheld local diagnosis APK", "error_label": failure_text,
            "checklist_retained": True, "retry_ready": True, "trace": trace}


def duplicate_demo(device, output):
    process = pid(device)
    node = device.find("Mở tài liệu")
    x0, y0, x1, y1 = map(int, re.findall(r"\d+", node.get("bounds", "")))
    x, y = (x0 + x1) // 2, (y0 + y1) // 2
    device.adb("shell", f"input tap {x} {y}; input tap {x} {y}; am start -a android.settings.SETTINGS -f 0x10000000")
    wait_until(lambda: any("com.android.settings" in line and "mCurrentFocus=Window" in line
                           for line in device.adb("shell", "dumpsys", "window", "displays").splitlines()),
               "Settings did not take focus from the maintenance app")
    background_trace = [event for module, event, _ in read_events(device, process) if module == "manual"]
    back(device)
    if background_trace != ["tap", "request"]:
        raise RuntimeError(f"Did not observe background during the pending request: {background_trace}")
    device.find("Hồ sơ bơm tuần hoàn", timeout=60)
    trace = [(event, t) for module, event, t in read_events(device, process) if module == "manual"]
    if pid(device) != process or [event for event, _ in trace] != ["tap", "request", "installed", "ready"]:
        raise RuntimeError(f"Repeated input produced unexpected events: {trace}")
    capture(device, output, "05-tai-lieu-sau-khi-quay-lai")
    back(device)
    device.find("1/3 mục")
    return {"attempted_taps": 2, "foreground_changed_during_install": True,
            "foreground_app_during_install": "Android Settings", "request_count": 1,
            "ready_count": 1, "same_process": True, "trace": trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--adb", required=True)
    parser.add_argument("--serial", required=True)
    parser.add_argument("--bundletool", type=Path, default=BUNDLETOOL)
    parser.add_argument("--matrix-dir", type=Path, default=OUTPUT)
    parser.add_argument("--selection", type=Path, default=Path("artifacts/delivery-selection/selection.json"))
    parser.add_argument("--output", type=Path, default=Path("artifacts/android17-demo"))
    args = parser.parse_args()
    device = Device(args.adb, args.serial)
    info = device_info(device, args.serial)
    selection = json.loads(args.selection.read_bytes())
    selected = next(item for item in selection["evaluations"]
                    if item["network"] == "slow" and item["budget_bytes"] == 1088500)
    policy = selected["methods"]["selector"]
    if policy != "P001":
        raise RuntimeError("This demo requires the selected policy with PDF preinstalled")
    digest, _ = install_policy(device, args.bundletool, args.matrix_dir, policy,
                                selected["candidates"][policy], args.adb, args.serial)
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    results = {"device": info, "policy": policy, "local_apks_sha256": digest, "local_testing": True, "scenarios": {}}
    for name, scenario in (("offline", offline_demo), ("failure_retry", failure_demo), ("duplicate_background", duplicate_demo)):
        results["scenarios"][name] = scenario(device, output)
        write_json(output / "android17-demo.json", results)
        print(f"PASS {name}", flush=True)


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
        sys.exit(str(error))

