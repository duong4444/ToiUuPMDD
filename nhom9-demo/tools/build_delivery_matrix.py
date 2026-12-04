"""Build and measure the eight release-D delivery policies on one Android 17 device spec."""
import argparse
import csv
import hashlib
import io
import json
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from build_study_apks import BUNDLE, DISTRIBUTION, MODULES, ROOT, WRAPPER, run_java, source_digest


OUTPUT = Path("artifacts/delivery-matrix")
BUNDLETOOL = Path("artifacts/pilot/bundletool-all-1.18.3.jar")
DEVICE_SPEC = Path("artifacts/pilot/android17-device.json")
BASE = frozenset()
ALL = frozenset(MODULES)


def module_sets():
    for mask in range(1 << len(MODULES)):
        yield frozenset(module for index, module in enumerate(MODULES) if mask & (1 << index))


def ordered(modules):
    return [module for module in MODULES if module in modules]


def policy_id(modules):
    return "P" + "".join("1" if module in modules else "0" for module in MODULES)


def sha(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def apk_sets(jar, bundle, policy, spec, folder):
    for mode, filename in (("measure", "device.apks"), ("local", "local.apks")):
        output = folder / filename
        flags = ("--local-testing",) if mode == "local" else ()
        run_java(jar, "build-apks", f"--bundle={bundle}", f"--output={output}",
                 f"--device-spec={spec}", "--overwrite", *flags)
        with zipfile.ZipFile(ROOT / output) as apk_set:
            expected = {f"splits/{name}-master.apk" for name in ("base", *MODULES)}
            if not expected <= set(apk_set.namelist()):
                raise RuntimeError(f"Expected separate master splits for {policy_id(policy)} in {output}")
    return folder / "device.apks"


def verify_manifests(jar, bundle, policy):
    dist = DISTRIBUTION
    for module in MODULES:
        xml = run_java(jar, "dump", "manifest", f"--bundle={bundle}", f"--module={module}", capture=True)
        manifest = ET.fromstring(xml)
        delivery = manifest.find(f"./{dist}module/{dist}delivery")
        mode = "install-time" if module in policy else "on-demand"
        if delivery is None or [node.tag for node in delivery] != [f"{dist}{mode}"]:
            raise RuntimeError(f"Unexpected delivery of {module} in {bundle}: expected {mode}")
        if mode == "install-time":
            removable = delivery[0].find(f"{dist}removable")
            if removable is None or removable.get(f"{dist}value") != "true":
                raise RuntimeError(f"Install-time split {module} must remain removable in {bundle}")


def size(jar, apks, spec, installed=None):
    flags = () if installed is None else ("--modules=" + ",".join(("base", *ordered(installed))),)
    output = run_java(jar, "get-size", "total", f"--apks={apks}", f"--device-spec={spec}",
                      *flags, capture=True)
    rows = list(csv.DictReader(io.StringIO(output)))
    if len(rows) != 1 or set(rows[0]) != {"MIN", "MAX"}:
        raise RuntimeError(f"Unexpected bundletool size interval: {output!r}")
    interval = [int(rows[0][key]) for key in ("MIN", "MAX")]
    if not 0 < interval[0] <= interval[1]:
        raise RuntimeError(f"Invalid bundletool size interval: {interval}")
    return interval


def write_json(path, data):
    target = ROOT / path
    temp = target.with_suffix(".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(target)


def build_policy(jar, spec, folder, policy, origin, offline):
    args = [":app:bundleRelease", "-PstudyVariant=D",
            f"-PinstallTimeModules={','.join(ordered(policy))}", "--console=plain"]
    if offline:
        args.append("--offline")
    run_java(WRAPPER, *args)
    if source_digest() != origin["source_sha256"]:
        raise RuntimeError("Application sources changed during the delivery study")
    (ROOT / folder).mkdir(parents=True, exist_ok=True)
    bundle = folder / "app.aab"
    shutil.copyfile(ROOT / BUNDLE, ROOT / bundle)
    verify_manifests(jar, bundle, policy)
    apks = apk_sets(jar, bundle, policy, spec, folder)
    initial = size(jar, apks, spec)
    states = {state: size(jar, apks, spec, state) for state in module_sets() if policy <= state}
    if states[policy] != initial:
        raise RuntimeError(f"Explicit initial size disagrees with the default in {policy_id(policy)}")
    if any(a[i] > b[i] for s, a in states.items() for t, b in states.items()
           if s < t for i in (0, 1)):
        raise RuntimeError(f"Cumulative size decreased in {policy_id(policy)}")
    return {
        **origin,
        "policy": policy_id(policy),
        "install_time": ordered(policy),
        "gradle_arguments": args,
        "initial": initial,
        "states": [{"installed": ordered(state), "min_bytes": v[0], "max_bytes": v[1]}
                   for state, v in sorted(states.items(), key=lambda pair: policy_id(pair[0]))],
        "artifacts": {name: sha(folder / name) for name in ("app.aab", "device.apks", "local.apks")},
    }


def load_cached(folder, policy, origin):
    record = ROOT / folder / "measurement.json"
    if record.is_file():
        previous = json.loads(record.read_text(encoding="utf-8"))
        if (all(previous.get(key) == value for key, value in origin.items())
            and previous.get("policy") == policy_id(policy)
            and set(previous.get("artifacts", {})) == {"app.aab", "device.apks", "local.apks"}
            and all((ROOT / folder / name).is_file() and sha(folder / name) == digest
                    for name, digest in previous["artifacts"].items())):
            return previous
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundletool", type=Path, default=BUNDLETOOL)
    parser.add_argument("--device-spec", type=Path, default=DEVICE_SPEC)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--offline", action="store_true", help="Use the Gradle dependency cache")
    parser.add_argument("--resume", action="store_true", help="Reuse matching verified policy artifacts")
    args = parser.parse_args()
    spec = json.loads((ROOT / args.device_spec).read_text(encoding="utf-8"))
    if spec.get("sdkVersion") != 37 or not all(spec.get(k) for k in ("supportedAbis", "screenDensity", "supportedLocales")):
        parser.error("A full Android 17/API 37 device spec is required")
    origin = {
        "release": "D",
        "source_sha256": source_digest(),
        "device_spec_sha256": sha(args.device_spec),
        "bundletool_version": run_java(args.bundletool, "version", capture=True).strip(),
        "bundletool_sha256": sha(args.bundletool),
    }
    (ROOT / args.output).mkdir(parents=True, exist_ok=True)
    saved_spec = ROOT / args.output / "android17-device.json"
    if (ROOT / args.device_spec).resolve() != saved_spec.resolve():
        shutil.copyfile(ROOT / args.device_spec, saved_spec)
    records = []
    for policy in module_sets():
        identifier = policy_id(policy)
        folder = args.output / identifier
        cached = load_cached(folder, policy, origin) if args.resume else None
        print(f"{'Reusing' if cached else 'Building'} {identifier}: {ordered(policy)}", flush=True)
        record = cached or build_policy(args.bundletool, args.device_spec, folder, policy, origin, args.offline)
        write_json(folder / "measurement.json", record)
        records.append(record)
        print(f"{identifier} estimated initial bytes: {record['initial']}", flush=True)
    records.sort(key=lambda record: record["policy"])
    if sum(len(record["states"]) for record in records) != 3 ** len(MODULES):
        raise RuntimeError("Incomplete matrix of cumulative states")
    write_json(args.output / "matrix.json", {
        **origin, "modules": list(MODULES), "size_field": "max_bytes",
        "device": {k: spec[k] for k in ("sdkVersion", "supportedAbis", "screenDensity", "supportedLocales")},
        "policies": records,
    })
    with (ROOT / args.output / "size-states.csv").open("w", encoding="utf-8", newline="") as stream:
        fields = ("policy", "install_time", "installed", "min_bytes", "max_bytes")
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for record in records:
            for state in record["states"]:
                writer.writerow({**state, "policy": record["policy"],
                                 "install_time": "+".join(record["install_time"]),
                                 "installed": "+".join(state["installed"])})
    print(f"Results: {args.output / 'matrix.json'}", flush=True)


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))

