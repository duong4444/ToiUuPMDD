"""Install and verify the selector and frequency policies on the dedicated Android 17 AVD."""
import argparse
import json
import re
import sys
from pathlib import Path

from build_delivery_matrix import BUNDLETOOL, OUTPUT, ROOT, run_java, sha, write_json
from smoke_android17 import PACKAGE, Device
from smoke_modules_android17 import FEATURES, open_clean_case, validate_events, verify_feature


ALL_FEATURES = (("manual", "Mở tài liệu", "Hồ sơ bơm tuần hoàn"), *FEATURES)


def install_policy(device, jar, matrix_dir, identifier, candidate, adb, serial):
    apk_set = (matrix_dir / identifier / "local.apks").resolve()
    digest = sha(apk_set)
    if digest != candidate["local_apks_sha256"]:
        raise RuntimeError(f"The APK set for {identifier} does not match the selector result")
    if f"package:{PACKAGE}" in device.adb("shell", "pm", "list", "packages", PACKAGE).splitlines():
        device.adb("uninstall", PACKAGE)
    if apk_set.is_relative_to(ROOT):
        apk_set = apk_set.relative_to(ROOT)
    run_java(jar, "install-apks", f"--apks={apk_set}",
             f"--adb={adb}", f"--device-id={serial}", capture=True)
    paths = device.adb("shell", "pm", "path", PACKAGE).splitlines()
    if not any(path.endswith("/base.apk") for path in paths):
        raise RuntimeError(f"Base package was not installed for {identifier}")
    actual = set(name for path in paths for name in re.findall(r"/split_(manual|diagnosis|report)\.apk$", path))
    if actual != set(candidate["install_time"]):
        raise RuntimeError(f"{identifier} initial installed splits {sorted(actual)} differ from the manifest policy")
    return digest, actual


def smoke_policy(device, jar, matrix_dir, output, identifier, candidate, adb, serial):
    folder = output / identifier
    folder.mkdir(parents=True, exist_ok=True)
    digest, actual = install_policy(device, jar, matrix_dir, identifier, candidate, adb, serial)

    open_clean_case(device)
    for feature in ALL_FEATURES:
        verify_feature(device, *feature)

    log = device.delivery_log()
    (folder / "android17-delivery.log").write_text(log + "\n", encoding="utf-8")
    return {
        "policy": identifier, "install_time": candidate["install_time"], "local_apks_sha256": digest,
        "initial_splits_verified": True, "android17_log": f"{identifier}/android17-delivery.log",
        "features": {module: validate_events(module, log, module in actual) for module, _, _ in ALL_FEATURES},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--adb", required=True)
    parser.add_argument("--serial", required=True)
    parser.add_argument("--bundletool", type=Path, default=BUNDLETOOL)
    parser.add_argument("--matrix-dir", type=Path, default=OUTPUT)
    parser.add_argument("--selection", type=Path, default=Path("artifacts/delivery-selection/selection.json"))
    parser.add_argument("--network", required=True)
    parser.add_argument("--budget", required=True, type=int)
    parser.add_argument("--output", type=Path, default=Path("artifacts/delivery-smoke"))
    args = parser.parse_args()

    device = Device(args.adb, args.serial)
    if not args.serial.startswith("emulator-") or "Nhom9_API37" not in device.adb("emu", "avd", "name").splitlines():
        parser.error(f"This test resets {PACKAGE} only on the dedicated Nhom9_API37 emulator")
    release = device.adb("shell", "getprop", "ro.build.version.release")
    api = device.adb("shell", "getprop", "ro.build.version.sdk")
    if (release, api) != ("17", "37"):
        parser.error("Android 17/API 37 is required")

    selection = json.loads(args.selection.read_text(encoding="utf-8"))
    run = next((item for item in selection["evaluations"]
                if item["network"] == args.network and item["budget_bytes"] == args.budget), None)
    if run is None or run["methods"]["selector"] is None:
        parser.error("Select a network and budget with a feasible selector result")
    results = {}
    methods = {method: run["methods"][method] for method in ("selector", "frequency")}
    for identifier in dict.fromkeys(methods.values()):
        if not re.fullmatch(r"P[01]{3}", identifier):
            raise ValueError(f"Invalid policy ID {identifier}")
        print(f"Testing {identifier} on Android {release}", flush=True)
        results[identifier] = smoke_policy(device, args.bundletool, args.matrix_dir, args.output,
                                           identifier, run["candidates"][identifier], args.adb, args.serial)
        print(f"PASS: {identifier}", flush=True)

    write_json(args.output.resolve() / "android17-smoke.json", {
        "android_release": release, "android_api": int(api), "avd": "Nhom9_API37",
        "source": "bundletool local testing", "network_used_for_selection": args.network,
        "budget_bytes": args.budget, "methods": methods, "policies": results,
    })


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError) as error:
        sys.exit(str(error))

