"""Verify the actual testing APK before exposing its download link."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def digest(stream):
    result = hashlib.sha256()
    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
        result.update(chunk)
    return result.hexdigest()


apk = Path(sys.argv[1]).resolve()
require(apk.is_file() and apk.stat().st_size > 0, "APK is missing or empty")
sdk = Path(os.environ["ANDROID_HOME"])
build_tools = sdk / "build-tools/35.0.0"
signature = subprocess.check_output(
    [str(build_tools / "apksigner"), "verify", "--verbose", "--print-certs", str(apk)],
    text=True,
)
subprocess.run([str(build_tools / "zipalign"), "-c", "4", str(apk)], check=True)
signer = re.search(r"Signer #1 certificate SHA-256 digest: ([0-9a-fA-F]+)", signature)
require(signer is not None, "Verified APK signer fingerprint is missing")
signing_report = Path("testing-signing-report.txt")
require(signing_report.is_file(), "Gradle signing report is missing")
debug_config = None
debug_fingerprint = None
in_debug_variant = False
for raw_line in signing_report.read_text().splitlines():
    line = raw_line.strip()
    if line.startswith("Variant: "):
        in_debug_variant = line == "Variant: debug"
    elif in_debug_variant and line.startswith("Config: "):
        debug_config = line.removeprefix("Config: ")
    elif in_debug_variant and line.startswith("SHA-256: "):
        debug_fingerprint = line.removeprefix("SHA-256: ").replace(":", "").lower()
require(debug_config == "debug" and debug_fingerprint is not None,
        "Gradle did not report a debug signing identity")
require(debug_fingerprint == signer.group(1).lower(),
        "APK signer does not match Gradle's actual debug signing identity")

analyzers = [sdk / "cmdline-tools/latest/bin/apkanalyzer"]
analyzers.extend(sorted(sdk.glob("cmdline-tools/*/bin/apkanalyzer")))
if shutil.which("apkanalyzer"):
    analyzers.append(Path(shutil.which("apkanalyzer")))
analyzer = next((candidate for candidate in analyzers if candidate.is_file()), None)
require(analyzer is not None, "Android SDK apkanalyzer is unavailable")
manifest_xml = subprocess.check_output([str(analyzer), "manifest", "print", str(apk)], text=True)
manifest = ET.fromstring(manifest_xml)
android = "{http://schemas.android.com/apk/res/android}"
application = manifest.find("application")
require(application is not None, "APK application declaration is missing")
require(manifest.get("package") == "com.aaris.quran.testing", "Testing package is not isolated")
require(manifest.get(android + "versionCode") == "6", "Unexpected testing version code")
require(manifest.get(android + "versionName") == "0.5.0-test", "Unexpected testing version name")
require(application.get(android + "label") == "Aaris Quran Test", "Testing launcher label is missing")
require(application.get(android + "debuggable") == "true", "This must be the requested debug build")
require(application.get(android + "testOnly", "false") == "false", "APK requires adb-only installation")
sdk_decl = manifest.find("uses-sdk")
require(sdk_decl is not None and sdk_decl.get(android + "minSdkVersion") == "26"
        and sdk_decl.get(android + "targetSdkVersion") == "35", "Unexpected supported Android API levels")
require(any(provider.get(android + "authorities") == "com.aaris.quran.testing.research"
            for provider in application.findall("provider")), "Testing provider authority is incorrect")

database_hashes = {}
with zipfile.ZipFile(apk) as archive:
    names = archive.namelist()
    require(len(names) == len(set(names)), "APK contains duplicate ZIP entries")
    raw = archive.read("assets/easy-hindi/manifest.json")
    require(raw == Path("app/src/main/assets/easy-hindi/manifest.json").read_bytes(),
            "Embedded Hindi manifest differs from the rebuilt source")
    hindi = json.loads(raw)
    require(hindi["editionId"] == "aaris_easy_hindi" and hindi["version"] == "1.3.0",
            "Wrong Hindi edition")
    require(hindi["surahRange"] == [1, 114] and hindi["ayahCount"] == 6236,
            "Incomplete Hindi edition")
    require([entry["surah"] for entry in hindi["surahs"]] == list(range(2, 115)),
            "Hindi chapter list is incomplete")
    fatiha_raw = archive.read("assets/fatiha-hindi.json")
    require(hashlib.sha256(fatiha_raw).hexdigest() == hindi["fatihaSha256"], "Fatiha hash mismatch")
    require(set(json.loads(fatiha_raw)["verses"]) == {str(i) for i in range(1, 8)}, "Incomplete Fatiha")
    ayahs = 7
    for entry in hindi["surahs"]:
        payload = archive.read(f"assets/easy-hindi/{entry['surah']:03d}.json")
        require(hashlib.sha256(payload).hexdigest() == entry["sha256"], "Hindi chapter hash mismatch")
        chapter = json.loads(payload)
        require(chapter["surah"] == entry["surah"], "Hindi chapter identity mismatch")
        require(set(chapter["verses"]) == {str(i) for i in range(1, entry["ayahCount"] + 1)},
                "Hindi verse coordinates are incomplete")
        ayahs += len(chapter["verses"])
    require(ayahs == 6236, "Hindi verse total is incorrect")
    for database, receipt in [("quran.sqlite", "content-manifest.json"),
                              ("translations.sqlite", "translations-manifest.json"),
                              ("hadith.sqlite", "hadith-manifest.json")]:
        declared = json.loads(archive.read("assets/" + receipt))["sqlite_sha256"]
        with archive.open("assets/" + database) as stream:
            observed = digest(stream)
        require(observed == declared, database + " hash mismatch")
        database_hashes[database] = observed

with apk.open("rb") as stream:
    apk_sha256 = digest(stream)
report = {
    "status": "PASS", "apk": apk.name, "bytes": apk.stat().st_size, "sha256": apk_sha256,
    "applicationId": "com.aaris.quran.testing", "label": "Aaris Quran Test",
    "versionName": "0.5.0-test", "versionCode": 6, "debuggable": True, "testOnly": False,
    "minSdk": 26, "targetSdk": 35, "signatureVerified": True,
    "signingIdentity": "runner debug certificate", "signerSha256": signer.group(1).lower(),
    "sourceCommit": os.environ["SOURCE_COMMIT"], "buildCommit": os.environ["GITHUB_SHA"],
    "workflowRunId": os.environ["GITHUB_RUN_ID"], "surahs": 114, "hindiAyahs": ayahs,
    "hindiEditionVersion": hindi["version"], "databaseSha256": database_hashes,
    "deviceOrEmulatorTestPerformed": False,
}
apk.with_suffix(".verification.json").write_text(json.dumps(report, indent=2) + "\n")
apk.with_suffix(".sha256").write_text(apk_sha256 + "  " + apk.name + "\n")
print(json.dumps(report, indent=2))
