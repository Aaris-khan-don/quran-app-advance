#!/usr/bin/env python3
"""Capture a pinned, local-only snapshot of Bukhari/Muslim translation editions.

Network is allowed only in this maintainer-side capture step. Normal builds remain offline.
Upstream bytes are pinned by Git blob SHA-1 and stored gzip-compressed with deterministic mtime.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import shutil
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "source-vault" / "hadith" / "fawaz" / "current"
UPSTREAM_REPO = "fawazahmed0/hadith-api"
UPSTREAM_COMMIT = "df57907be35291c91ad6a6691180e22ca9920784"

SOURCES = {
    "arabic/bukhari.txt.gz": {
        "path": "database/originals/ara-bukhari1.txt",
        "blob": "3169878b5f0519872662e8ad1de029f3468806df",
        "edition": "ara-bukhari1",
        "language": "ar",
    },
    "translations/bukhari-en.txt.gz": {
        "path": "database/originals/eng-bukhari.txt",
        "blob": "396bfa11f732d9f0097037bbc7daaebec3e1093c",
        "edition": "eng-bukhari",
        "language": "en",
        "translator": "Muhsin Khan",
    },
    "translations/bukhari-ur.txt.gz": {
        "path": "database/originals/urd-bukhari.txt",
        "blob": "e02e6c423a58d5ac4452807996d0a9b3e851ec3e",
        "edition": "urd-bukhari",
        "language": "ur",
        "translator": "Muhammad Dawood Raz",
        "translator_evidence": [
            "https://islamicurdubooks.com/hadith/hadith-.php?bookid=1&hadith_number=54",
            "https://forum.mohaddis.com/threads/17442/",
        ],
        "translator_identity_note": "Known-anchor wording matches the Muhammad Dawood Raz Bukhari edition; source rows remain byte-preserved.",
    },
    "arabic/muslim.txt.gz": {
        "path": "database/originals/ara-muslim1.txt",
        "blob": "df2f635b69fd4e7cae8aaddb12fc929de5ad5daa",
        "edition": "ara-muslim1",
        "language": "ar",
    },
    "translations/muslim-en.txt.gz": {
        "path": "database/originals/eng-muslim.txt",
        "blob": "e96a69e173f84291c57fb62ab3b733f5cc39de67",
        "edition": "eng-muslim",
        "language": "en",
        "translator": "Abdul Hamid Siddiqui",
    },
    "translations/muslim-ur.txt.gz": {
        "path": "database/originals/urd-muslim.txt",
        "blob": "a7bd01a9f6095e947e20622d17b3235f174b927e",
        "edition": "urd-muslim",
        "language": "ur",
        "translator": None,
        "translator_identity_note": "Upstream machine-readable edition does not name its Urdu translator; Aaris must not invent one.",
    },
}

EXTRA = {
    "LICENSES/UPSTREAM_UNLICENSE.txt": {
        "path": "LICENSE",
        "blob": "fdddb29aa445bf3d6a5d843d6dd77e10a9f99657",
    },
    "META/UPSTREAM_REFERENCES.md": {
        "path": "References.md",
        "blob": "2f687c2f8a4c4f60ae25cb50ac968ad9e2aafdfb",
    },
}


def git_blob_sha1(data: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fetch(path: str, expected_blob: str) -> bytes:
    url = f"https://raw.githubusercontent.com/{UPSTREAM_REPO}/{UPSTREAM_COMMIT}/{path}"
    request = urllib.request.Request(url, headers={"User-Agent": "Aaris-Quran-source-capture/1"})
    with urllib.request.urlopen(request, timeout=120) as response:
        data = response.read()
    actual = git_blob_sha1(data)
    if actual != expected_blob:
        raise SystemExit(f"Upstream blob mismatch for {path}: expected {expected_blob}, got {actual}")
    return data


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)

    manifest_files = {}
    source_records = {}
    for relative, spec in SOURCES.items():
        raw = fetch(spec["path"], spec["blob"])
        target = OUT / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        compressed = gzip.compress(raw, compresslevel=9, mtime=0)
        target.write_bytes(compressed)
        manifest_files[relative] = sha256(compressed)
        source_records[relative] = {
            **spec,
            "upstream_raw_sha256": sha256(raw),
            "compressed_sha256": sha256(compressed),
            "raw_bytes": len(raw),
        }

    for relative, spec in EXTRA.items():
        raw = fetch(spec["path"], spec["blob"])
        target = OUT / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
        manifest_files[relative] = sha256(raw)

    manifest = {
        "schema": 1,
        "provider": "fawazahmed0/hadith-api",
        "upstream_repo": UPSTREAM_REPO,
        "upstream_commit": UPSTREAM_COMMIT,
        "capture_mode": "PINNED_GITHUB_RAW",
        "runtime_network_required": False,
        "use_scope": "NON_COMMERCIAL_PREVIEW_WITH_SOURCE_ATTRIBUTION",
        "rights_note": (
            "The upstream repository publishes its software/data tree under the Unlicense, while "
            "individual translation authorship may carry separate rights. Aaris preserves author/source "
            "attribution and uses this lane only in the non-commercial preview build."
        ),
        "join_policy": "UNIQUE_ARABIC_IDENTITY_ONLY; NEVER NUMBER_ONLY; NEVER_FUZZY",
        "sources": source_records,
        "files": manifest_files,
    }
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "provider": manifest["provider"],
        "commit": UPSTREAM_COMMIT,
        "files": len(manifest_files),
        "output": str(OUT),
    }, indent=2))


if __name__ == "__main__":
    main()
