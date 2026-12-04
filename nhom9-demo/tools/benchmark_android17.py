"""Measure local split delivery on clean Android 17 installs, alternating policy order."""
import argparse
import csv
import hashlib
import json
import re
import statistics
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

from build_delivery_matrix import BUNDLETOOL, MODULES, OUTPUT, write_json
from smoke_android17 import PACKAGE, Device
from smoke_policy_android17 import ALL_FEATURES, install_policy
from smoke_release_android17 import back


CASE = "TB-01"
FIRST = "first_open"
WARM = "reopen_same_process"
RESTART = "reopen_after_restart"
WORKFLOW = (("manual", FIRST), ("diagnosis", FIRST), ("manual", WARM),
            ("report", FIRST), ("diagnosis", WARM), ("report", WARM), ("report", RESTART))
JOURNEY_STEPS = WORKFLOW[:4]
CLICK_LABELS = {module: label for module, label, _ in ALL_FEATURES}
TRACE = re.compile(r"event=(manual|diagnosis|report)_(\w+) device=TB-01 time_ms=(\d+)")
MAIN_WINDOW = f"{PACKAGE}/{PACKAGE}.MainActivity"
SOURCE = "bundletool local testing on Android Emulator"


def screen(device, *labels, timeout=24):
    deadline = time.monotonic() + timeout
    visible = {}
    while time.monotonic() < deadline:
        try:
            visible = {node.get("text"): node for node in device.ui() if node.get("text")}
            if all(label in visible for label in labels):
                return visible
        except (subprocess.SubprocessError, ET.ParseError):
            pass
        time.sleep(0.2)
    raise RuntimeError(f"Expected {labels}, visible {list(visible)}")


def prepare_case(device, restart=False):
    device.start()
    if restart:
        device.tap("Lịch sử ca")
        history = screen(device, "Bản nháp", "Bơm tuần hoàn")
        device.tap_node(history["Bơm tuần hoàn"])
        return screen(device, "1/3 mục", *CLICK_LABELS.values())
    device.tap("Bơm tuần hoàn")
    nodes = screen(device, "0/3 mục", "Vỏ bơm và điểm gá", "Lưu bản nháp")
    device.tap_node(nodes["Vỏ bơm và điểm gá"])
    device.tap_node(nodes["Lưu bản nháp"])
    return screen(device, "1/3 mục", "Đã lưu bản nháp", *CLICK_LABELS.values())


def read_events(device, pid):
    log = device.adb("logcat", "-d", "-v", "raw", "-s", f"--pid={pid}", "Nhom9Delivery:I", "*:S")
    return [(module, event, int(t)) for module, event, t in TRACE.findall(log)]


def wait_main(device):
    deadline = time.monotonic() + 16
    while time.monotonic() < deadline:
        windows = device.adb("shell", "dumpsys", "window", "displays")
        if any(MAIN_WINDOW in line for line in windows.splitlines() if "mCurrentFocus" in line):
            return
        time.sleep(0.15)
    raise RuntimeError("MainActivity did not regain focus")


def measure_open(device, pid, node, module, already_installed, limit=25):
    previous = len(read_events(device, pid))
    device.tap_node(node)
    end = time.monotonic() + limit
    events = []
    while time.monotonic() < end:
        events = read_events(device, pid)[previous:]
        if any(event in ("ready", "failed") for _, event, _ in events):
            break
        time.sleep(0.17)
    names = [event for _, event, _ in events]
    stamps = {event: tick for _, event, tick in events}
    expected = ["tap", "already_installed", "ready"] if already_installed else ["tap", "request", "installed", "ready"]
    status = "ok"
    if names != expected or any(m != module for m, _, _ in events):
        status = "delivery_failed" if "failed" in names else "unexpected_trace"
        if not events:
            status = "missing_trace"
    elif list(stamps.values()) != sorted(stamps.values()):
        status = "nonmonotonic_trace"
    return {
        "status": status, "events": [{"module": m, "event": event, "elapsed_ms": tick} for m, event, tick in events],
        "request_count": names.count("request"), "tap_ms": stamps.get("tap"),
        "request_ms": stamps.get("request"), "installed_ms": stamps.get("installed"), "ready_ms": stamps.get("ready"),
        "tap_to_ready_ms": stamps["ready"] - stamps["tap"] if status == "ok" else None,
        "request_to_installed_ms": stamps["installed"] - stamps["request"]
        if status == "ok" and "request" in stamps else None,
        "error": "" if status == "ok" else f"expected {expected}, observed {events}",
    }


def run_case(device, args, candidate, identifier, run_id, metadata):
    installed = set(candidate["install_time"])
    rows = []
    blocked = ""
    pid = None
    nodes = {}
    warm_pid = None
    try:
        _, actual = install_policy(device, args.bundletool, args.matrix_dir, identifier, candidate, args.adb, args.serial)
        if actual != installed:
            raise RuntimeError("Installed modules differ from the planned policy")
        nodes = prepare_case(device)
        pid = device.adb("shell", "pidof", "-s", PACKAGE)
        warm_pid = pid
    except (OSError, RuntimeError, subprocess.SubprocessError) as error:
        blocked = f"setup: {error}"

    for module, stage in WORKFLOW:
        condition = "preinstalled" if module in candidate["install_time"] else (
            "on_demand" if stage == FIRST else "cached_on_demand")
        row = {"run_id": run_id, "policy": identifier, "module": module, "stage": stage,
               "condition": condition, "case": CASE, "measurement_source": SOURCE,
               "source_sha256": metadata["source_sha256"], "apk_set_sha256": candidate["local_apks_sha256"],
               "device_build": metadata["device_build"], "api": metadata["android_api"],
               "initial_modules": "+".join(candidate["install_time"]),
               "modules_before": "+".join(m for m in MODULES if m in installed),
               "status": "blocked", "error": blocked, "delivery_error_code": None}
        if not blocked:
            try:
                if stage == RESTART:
                    device.adb("shell", "am", "force-stop", PACKAGE)
                    nodes = prepare_case(device, restart=True)
                    pid = device.adb("shell", "pidof", "-s", PACKAGE)
                    if warm_pid == pid:
                        raise RuntimeError("Process PID did not change after stopping the app")
                row["pid"] = pid
                row.update(measure_open(device, pid, nodes[CLICK_LABELS[module]], module, module in installed))
                if row["status"] != "ok":
                    blocked = f"{module}/{stage}: {row['error']}"
                    if row["status"] == "delivery_failed":
                        try:
                            labels = screen(device, "Thử lại", timeout=6)
                            match = re.search(r"\(mã (-?\d+)\)", " ".join(labels))
                            row["delivery_error_code"] = int(match[1]) if match else None
                        except RuntimeError:
                            pass
                else:
                    installed.add(module)
                    back(device)
                    wait_main(device)
            except (OSError, RuntimeError, subprocess.SubprocessError) as error:
                blocked = f"{module}/{stage}: {error}"
                if row["status"] != "ok":
                    row.update(status="harness_error", error=blocked)
        row["modules_after"] = "+".join(m for m in MODULES if m in installed)
        rows.append(row)
    return rows


def percentile(values, percent):
    return sorted(values)[(percent * len(values) + 99) // 100 - 1] if values else None


def summarize(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[(row["policy"], row["module"], row["stage"], row["condition"])].append(row)
    summary = []
    for (policy, module, stage, condition), samples in sorted(groups.items()):
        successes = [r for r in samples if r["status"] == "ok"]
        times = [r["tap_to_ready_ms"] for r in successes]
        installs = [r["request_to_installed_ms"] for r in successes if r["request_to_installed_ms"] is not None]
        summary.append({
            "policy": policy, "module": module, "stage": stage, "condition": condition,
            "planned": len(samples), "successful": len(successes),
            "failed": len(samples) - len(successes), "blocked": sum(r["status"] == "blocked" for r in samples),
            "tap_to_ready_median_ms": statistics.median(times) if times else None,
            "tap_to_ready_p90_ms": percentile(times, 90),
            "request_to_installed_median_ms": statistics.median(installs) if installs else None,
            "request_to_installed_p90_ms": percentile(installs, 90),
            "install_requests": sum(r.get("request_count", 0) for r in samples),
        })
    return summary


def summarize_journeys(rows):
    groups = defaultdict(list)
    for row in rows:
        if (row["module"], row["stage"]) in JOURNEY_STEPS:
            groups[row["run_id"]].append(row)
    journeys = []
    for identifier, steps in groups.items():
        completed = len(steps) == len(JOURNEY_STEPS) and all(row["status"] == "ok" for row in steps)
        failed_at = next((f"{row['module']}/{row['stage']}" for row in steps if row["status"] != "ok"), "")
        journeys.append({
            "run_id": identifier, "policy": steps[0]["policy"], "completed": completed,
            "first_failed_step": failed_at, "modules_after": steps[-1]["modules_after"],
            "install_requests": sum(row.get("request_count", 0) for row in steps),
            "total_tap_to_ready_ms": sum(row["tap_to_ready_ms"] for row in steps) if completed else None,
        })
    return journeys


def write_csv(path, rows, omit=()):
    if not rows:
        return
    fields = list(dict.fromkeys(key for row in rows for key in row if key not in omit))
    with path.open("w", encoding="utf-8", newline="") as file:
        out = csv.DictWriter(file, fieldnames=fields, extrasaction="ignore")
        out.writeheader()
        out.writerows(rows)


def device_info(device, serial):
    avd = device.adb("emu", "avd", "name").splitlines()
    version = device.adb("shell", "getprop", "ro.build.version.release")
    api = device.adb("shell", "getprop", "ro.build.version.sdk")
    if not serial.startswith("emulator-") or "Nhom9_API37" not in avd or (version, api) != ("17", "37"):
        raise RuntimeError("The benchmark resets only its app on the dedicated Nhom9_API37 emulator")
    return {"avd": "Nhom9_API37", "android_release": version, "android_api": int(api),
            "device_build": device.adb("shell", "getprop", "ro.build.fingerprint"),
            "model": device.adb("shell", "getprop", "ro.product.model"),
            "abi": device.adb("shell", "getprop", "ro.product.cpu.abi"),
            "screen_size": device.adb("shell", "wm", "size"),
            "screen_density": device.adb("shell", "wm", "density")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--adb", required=True)
    parser.add_argument("--serial", required=True)
    parser.add_argument("--bundletool", type=Path, default=BUNDLETOOL)
    parser.add_argument("--matrix-dir", type=Path, default=OUTPUT)
    parser.add_argument("--selection", type=Path, default=Path("artifacts/delivery-selection/selection.json"))
    parser.add_argument("--budget", type=int, default=1088500)
    parser.add_argument("--network", default="slow")
    parser.add_argument("--rounds", type=int, default=20)
    parser.add_argument("--output", type=Path, default=Path("artifacts/android17-benchmark"))
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    if args.rounds < 1:
        parser.error("Round count must be positive")
    device = Device(args.adb, args.serial)
    selection_bytes = args.selection.read_bytes()
    selection = json.loads(selection_bytes)
    evaluation = next((item for item in selection["evaluations"]
                       if (item["network"], item["budget_bytes"]) == (args.network, args.budget)), None)
    if not evaluation or evaluation["status"] != "selected":
        parser.error("Choose an evaluation with a feasible policy")
    policies = list(dict.fromkeys(evaluation["methods"][key] for key in ("selector", "frequency")))
    if any(not re.fullmatch(r"P[01]{3}", p) for p in policies):
        raise ValueError("Malformed policy ID")
    metadata = {**device_info(device, args.serial), "source": SOURCE, "source_sha256": selection["source_sha256"],
                "selection_sha256": hashlib.sha256(selection_bytes).hexdigest(), "budget_bytes": args.budget,
                "benchmark_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                "network_for_selection": args.network, "rounds": args.rounds, "policies": policies,
                "policy_artifacts": {p: evaluation["candidates"][p]["local_apks_sha256"] for p in policies},
                "steps": [list(case) for case in WORKFLOW], "journey": [list(case) for case in JOURNEY_STEPS]}
    output = args.output.resolve()
    runs = output / "runs"
    runs.mkdir(parents=True, exist_ok=True)
    metadata_file = output / "protocol.json"
    if metadata_file.exists():
        if not args.resume or json.loads(metadata_file.read_text(encoding="utf-8")) != metadata:
            raise RuntimeError("Choose a new output folder or resume an identical protocol")
    else:
        write_json(metadata_file, metadata)

    all_rows = []
    for round_number in range(1, args.rounds + 1):
        order = policies if round_number % 2 else list(reversed(policies))
        for identifier in order:
            run_id = f"r{round_number:02}-{identifier}"
            record = runs / f"{run_id}.json"
            if record.is_file() and args.resume:
                rows = json.loads(record.read_text(encoding="utf-8"))
            else:
                print(f"{run_id}: clean install", flush=True)
                rows = run_case(device, args, evaluation["candidates"][identifier], identifier, run_id, metadata)
                write_json(record, rows)
            all_rows.extend(rows)
            valid = sum(row["status"] == "ok" for row in rows)
            print(f"{run_id}: {valid}/{len(rows)} valid", flush=True)
            if valid != len(rows):
                print(next(row["error"] for row in rows if row["status"] != "ok"), flush=True)
            write_csv(output / "samples.csv", all_rows, omit=("events",))
            write_csv(output / "summary.csv", summarize(all_rows))
            write_csv(output / "journeys.csv", summarize_journeys(all_rows))
    print(f"Results: {output / 'summary.csv'}", flush=True)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        sys.exit(str(error))

