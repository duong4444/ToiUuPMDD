"""Test release APKs on the dedicated Nhom9 Android 17 emulator."""
import argparse
import hashlib
import json
import re
import struct
import time
import zlib
from pathlib import Path

from smoke_android17 import PACKAGE, Device


MATRIX = Path("artifacts/release-matrix")
REMOTE_DOWNLOADS = "/sdcard/Download"
PHOTO = "nhom9-test-photo.png"


def prepare_photo(device: Device) -> None:
    def png_chunk(kind: bytes, payload: bytes) -> bytes:
        return (struct.pack(">I", len(payload)) + kind + payload
                + struct.pack(">I", zlib.crc32(kind + payload)))

    width, height = 240, 150
    rows = []
    for y in range(height):
        pixels = bytearray()
        for x in range(width):
            frame = 35 < x < 205 and 26 < y < 124
            center = (x - 120) ** 2 + (y - 75) ** 2 < 32 ** 2
            pixels.extend((35, 91, 72) if center else (184, 202, 185) if frame else (246, 241, 231))
        rows.append(b"\x00" + pixels)
    data = b"\x89PNG\r\n\x1a\n"
    data += png_chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    data += png_chunk(b"IDAT", zlib.compress(b"".join(rows))) + png_chunk(b"IEND", b"")
    photo = MATRIX / PHOTO
    photo.write_bytes(data)
    device.adb("shell", "mkdir", "-p", REMOTE_DOWNLOADS)
    device.adb("push", str(photo), f"{REMOTE_DOWNLOADS}/{PHOTO}")


def back(device: Device) -> None:
    device.adb("shell", "input", "keyevent", "KEYCODE_BACK")


def tap_feature(device: Device, label: str) -> None:
    try:
        target = device.find(label, timeout=6)
    except RuntimeError:
        resolution = re.findall(r"\b(\d+)x(\d+)\b", device.adb("shell", "wm", "size"))
        width, height = map(int, resolution[-1])
        device.adb("shell", "input", "swipe", str(width // 2), str(int(height * 0.8)),
                   str(width // 2), str(int(height * 0.4)), "250")
        target = device.find(label)
    device.tap_node(target)


def report_names(device: Device) -> set[str]:
    listing = device.adb("shell", "ls", "-1", REMOTE_DOWNLOADS)
    return {line for line in listing.splitlines() if line.startswith("Bien-ban-TB-01-") and line.endswith(".pdf")}


def verify_draft_offline(device: Device) -> None:
    was_offline = device.adb("shell", "settings", "get", "global", "airplane_mode_on") == "1"
    try:
        if not was_offline:
            device.adb("shell", "cmd", "connectivity", "airplane-mode", "enable")
        for _ in range(15):
            connectivity = device.adb("shell", "dumpsys", "connectivity")
            if "Active default network: none" in connectivity:
                break
            time.sleep(1)
        else:
            raise RuntimeError("Android still has a default network in airplane mode")

        device.adb("shell", "am", "force-stop", PACKAGE)
        device.start()
        device.tap("Lịch sử ca")
        device.find("Bản nháp")
        device.tap("Bơm tuần hoàn")
        device.find("1/3 mục")
    finally:
        if not was_offline:
            device.adb("shell", "cmd", "connectivity", "airplane-mode", "disable")


def save_pdf(device: Device, test_photo: bool, output: Path) -> str:
    if test_photo:
        device.tap("Chọn ảnh")
        try:
            target = device.find(PHOTO, timeout=6, description_prefix=f"{PHOTO},")
        except RuntimeError:
            device.tap("Show roots")
            device.tap("Downloads")
            target = device.find(PHOTO, description_prefix=f"{PHOTO},")
        device.tap_node(target)
        device.find("Đã chọn một ảnh đính kèm")

    previous = report_names(device)
    device.tap("Lưu tệp PDF")
    save_button = device.find("SAVE")
    if not any(node.get("text") == "Downloads" for node in device.ui()):
        device.tap("Show roots")
        device.tap("Downloads")
        save_button = device.find("SAVE")
    device.tap_node(save_button)
    device.find("Đã lưu PDF", timeout=40)
    created = report_names(device) - previous
    if len(created) != 1:
        raise RuntimeError(f"Expected one new PDF in Downloads, got {created}")
    name = next(iter(created))
    destination = output / "smoke-report.pdf"
    device.adb("pull", f"{REMOTE_DOWNLOADS}/{name}", str(destination))
    if not destination.read_bytes().startswith(b"%PDF-"):
        raise RuntimeError("The exported file does not contain a PDF header")
    return name


def run_variant(device: Device, variant: str, test_photo: bool) -> dict:
    output = MATRIX / variant
    apk = output / "universal.apk"
    if not apk.is_file():
        raise RuntimeError(f"APK does not exist: {apk}")
    artifact_sha = hashlib.sha256(apk.read_bytes()).hexdigest()
    measurement = json.loads((output / "measurement.json").read_text(encoding="utf-8"))
    if artifact_sha != measurement["sha256"]:
        raise RuntimeError(f"Release {variant} does not match the measured artifact")

    packages = device.adb("shell", "pm", "list", "packages", PACKAGE).splitlines()
    if f"package:{PACKAGE}" in packages:
        device.adb("uninstall", PACKAGE)
    device.adb("install", str(apk))
    device.start()
    device.find("Chọn thiết bị")
    device.find("Chưa phân khu")
    device.find("TB-03")
    device.tap("Bơm tuần hoàn")
    try:
        device.find("0/3 mục", timeout=8)
    except RuntimeError:
        device.tap("Bơm tuần hoàn")
        device.find("0/3 mục")
    device.find("Xưởng A · Cụm cấp nước")
    device.tap("Vỏ bơm và điểm gá")
    device.find("1/3 mục")
    device.tap("Lưu bản nháp")
    device.find("Đã lưu bản nháp")
    verify_draft_offline(device)

    tap_feature(device, "Mở tài liệu")
    device.find("Hồ sơ bơm tuần hoàn")
    back(device)

    tap_feature(device, "Mở chẩn đoán")
    device.find("Chỉ báo thiết bị hiện cảnh báo?")
    device.tap("Có")
    device.find("Cảnh báo đã lặp lại trong ca này?")
    back(device)
    tap_feature(device, "Mở chẩn đoán")
    device.find("Cảnh báo đã lặp lại trong ca này?")
    device.tap("Có")
    device.find("Chuyển ca cho kỹ thuật viên")
    back(device)

    tap_feature(device, "Xuất PDF")
    device.find("Biên bản bảo trì")
    device.find("Chuyển ca cho kỹ thuật viên")
    remote_pdf = save_pdf(device, test_photo, output)

    summary = {
        "variant": variant,
        "android_api": 37,
        "apk_sha256": artifact_sha,
        "catalog_and_checklist": True,
        "missing_catalog_location_defaulted": True,
        "draft_restored_without_active_network": True,
        "manual": True,
        "diagnosis_answer_restored": True,
        "pdf_exported": True,
        "selected_photo_for_pdf": test_photo,
        "pdf_name_on_device": remote_pdf,
    }
    (output / "android17-smoke.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    print(f"PASS: release {variant} on Android 17", flush=True)
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--adb", required=True)
    parser.add_argument("--serial", required=True)
    parser.add_argument("--variants", nargs="+", choices=list("ABCD"), default=list("ABCD"))
    parser.add_argument("--with-photo", action="store_true")
    args = parser.parse_args()
    device = Device(args.adb, args.serial)
    if not args.serial.startswith("emulator-") or "Nhom9_API37" not in device.adb("emu", "avd", "name").splitlines():
        parser.error("This test resets only vn.nhom9.baotri on the dedicated Nhom9_API37 emulator")
    if device.adb("shell", "getprop", "ro.build.version.sdk") != "37":
        parser.error("Android 17/API 37 is required")
    device.adb("shell", "mkdir", "-p", REMOTE_DOWNLOADS)
    if args.with_photo:
        prepare_photo(device)
    for variant in args.variants:
        print(f"Testing release {variant}", flush=True)
        run_variant(device, variant, args.with_photo)


if __name__ == "__main__":
    main()
