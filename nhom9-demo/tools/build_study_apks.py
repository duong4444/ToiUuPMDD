"""Build four signed universal release APKs under the same delivery policy."""
import argparse
import csv
import hashlib
import json
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = Path("artifacts/release-matrix")
BUNDLE = Path("app/build/outputs/bundle/release/app-release.aab")
WRAPPER = Path("gradle/wrapper/gradle-wrapper.jar")
MODULES = ("manual", "diagnosis", "report")
DISTRIBUTION = "{http://schemas.android.com/apk/distribution}"
EXPECTED_ASSETS = {
    "assets/devices.json",
    "assets/manuals.json",
    "assets/decision_tree.json",
}
FIELDS = (
    "variant", "apk_bytes", "dex_zip_bytes", "resource_zip_bytes", "asset_zip_bytes",
    "native_zip_bytes", "other_zip_bytes", "zip_overhead_bytes", "sha256", "source_sha256",
)


def run_java(jar: Path, *args: str, capture: bool = False) -> str:
    result = subprocess.run(
        ["java", "-jar", str(jar), *args], cwd=ROOT, check=True,
        stdout=subprocess.PIPE if capture else None, text=True, encoding="utf-8", errors="replace",
    )
    return result.stdout if capture else ""


def source_digest() -> str:
    files = [ROOT / name for name in ("settings.gradle.kts", "build.gradle.kts", "gradle.properties")]
    files.append(ROOT / "gradle/wrapper/gradle-wrapper.properties")
    for module in ("app", *MODULES):
        folder = ROOT / module
        files.extend((folder / "build.gradle.kts", *folder.glob("*.pro")))
        files.extend(path for path in (folder / "src").rglob("*") if path.is_file())

    digest = hashlib.sha256()
    for file in sorted(files):
        digest.update(file.relative_to(ROOT).as_posix().encode("utf-8"))
        digest.update(b"\0")
        digest.update(hashlib.sha256(file.read_bytes()).digest())
    return digest.hexdigest()


def measure_apk(path: Path) -> dict[str, int]:
    fields = ("dex", "resource", "asset", "native", "other")
    result = {f"{field}_zip_bytes": 0 for field in fields}
    with zipfile.ZipFile(path) as apk:
        missing = EXPECTED_ASSETS - set(apk.namelist())
        if missing:
            raise RuntimeError(f"Universal APK is missing assets: {sorted(missing)}")
        for entry in apk.infolist():
            name = entry.filename
            if name.startswith("classes") and name.endswith(".dex") and "/" not in name:
                group = "dex"
            elif name == "resources.arsc" or name.startswith("res/"):
                group = "resource"
            elif name.startswith("assets/"):
                group = "asset"
            elif name.startswith("lib/"):
                group = "native"
            else:
                group = "other"
            result[f"{group}_zip_bytes"] += entry.compress_size
    apk_bytes = path.stat().st_size
    return {**result, "apk_bytes": apk_bytes, "zip_overhead_bytes": apk_bytes - sum(result.values())}


def verify_delivery(jar: Path, bundle: Path) -> None:
    for module in MODULES:
        xml = run_java(jar, "dump", "manifest", f"--bundle={bundle}", f"--module={module}", capture=True)
        manifest = ET.fromstring(xml)
        dist = f"./{DISTRIBUTION}module"
        condition = manifest.find(f"{dist}/{DISTRIBUTION}delivery/{DISTRIBUTION}install-time")
        if condition is None:
            raise RuntimeError(f"Expected install-time module in the APK study: {module}")
        fusing = manifest.find(f"{dist}/{DISTRIBUTION}fusing")
        if fusing is None or fusing.get(f"{DISTRIBUTION}include") != "true":
            raise RuntimeError(f"Universal APK must include this module: {module}")


def build_variant(jar: Path, output_dir: Path, variant: str, digest: str, offline: bool) -> None:
    print(f"Building release {variant}", flush=True)
    gradle_args = [":app:bundleRelease", f"-PstudyVariant={variant}", f"-PinstallTimeModules={','.join(MODULES)}", "--console=plain"]
    if offline:
        gradle_args.append("--offline")
    run_java(WRAPPER, *gradle_args)
    if source_digest() != digest:
        raise RuntimeError("Application sources changed during the study build")

    output = output_dir / variant
    (ROOT / output).mkdir(parents=True, exist_ok=True)
    bundle = output / "app.aab"
    shutil.copyfile(ROOT / BUNDLE, ROOT / bundle)
    verify_delivery(jar, bundle)
    if variant != "A":
        r8 = ROOT / "app/build/outputs/mapping/release"
        reports = ["configuration.txt", "mapping.txt", "seeds.txt", "usage.txt"]
        if variant in ("C", "D"):
            reports.append("resources.txt")
        for name in reports:
            if (r8 / name).is_file():
                shutil.copyfile(r8 / name, ROOT / output / name)
    apks = output / "universal.apks"
    run_java(jar, "build-apks", f"--bundle={bundle}", f"--output={apks}", "--mode=universal", "--overwrite")
    apk = ROOT / output / "universal.apk"
    with zipfile.ZipFile(ROOT / apks) as archive:
        with archive.open("universal.apk") as source, apk.open("wb") as destination:
            shutil.copyfileobj(source, destination)

    row = {
        "variant": variant,
        **measure_apk(apk),
        "sha256": hashlib.sha256(apk.read_bytes()).hexdigest(),
        "source_sha256": digest,
    }
    (ROOT / output / "measurement.json").write_text(
        json.dumps(row, indent=2) + "\n", encoding="utf-8",
    )


def write_summary(output_dir: Path) -> None:
    fingerprints = set()
    rows = []
    for variant in "ABCD":
        path = ROOT / output_dir / variant / "measurement.json"
        if path.is_file():
            row = json.loads(path.read_text(encoding="utf-8"))
            fingerprints.add(row["source_sha256"])
            rows.append(row)
    if len(fingerprints) != 1:
        raise RuntimeError("Matrix rows have different source fingerprints. Rebuild all four variants.")
    destination = ROOT / output_dir / "sizes.csv"
    with destination.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Results: {destination}", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundletool", type=Path, default=Path("artifacts/pilot/bundletool-all-1.18.3.jar"))
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--variants", nargs="+", choices=list("ABCD"), default=list("ABCD"))
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    if not (ROOT / args.bundletool).is_file():
        parser.error("Bundletool is missing. Run tools/prepare-pilot.ps1 or pass --bundletool.")
    digest = source_digest()
    for variant in args.variants:
        build_variant(args.bundletool, args.output, variant, digest, args.offline)
    write_summary(args.output)


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
