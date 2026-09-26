#!/usr/bin/env python3
"""Vendor pinned translated Sahih Bukhari/Muslim editions into the source vault.

Maintainer-side acquisition only. Normal builds remain network-free.
"""
from __future__ import annotations

import hashlib
import json
import re
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "source-vault" / "hadith" / "fawaz-translated-sahihs"
UPSTREAM_REPO = "fawazahmed0/hadith-api"
UPSTREAM_COMMIT = "df57907be35291c91ad6a6691180e22ca9920784"
RAW_BASE = f"https://raw.githubusercontent.com/{UPSTREAM_REPO}/{UPSTREAM_COMMIT}/"

FILES = {
    "ara-bukhari.txt": {
        "path": "database/originals/ara-bukhari.txt",
        "blob": "e62d3ae163a0132b083494ebd95859749e33e56a",
    },
    "eng-bukhari.txt": {
        "path": "database/originals/eng-bukhari.txt",
        "blob": "396bfa11f732d9f0097037bbc7daaebec3e1093c",
    },
    "ara-muslim.txt": {
        "path": "database/originals/ara-muslim.txt",
        "blob": "a0f3faed1e8e2d90e5ccc65e96fad4237b7e0e22",
    },
    "eng-muslim.txt": {
        "path": "database/originals/eng-muslim.txt",
        "blob": "e96a69e173f84291c57fb62ab3b733f5cc39de67",
    },
    "LICENSE": {
        "path": "LICENSE",
        "blob": "fdddb29aa445bf3d6a5d843d6dd77e10a9f99657",
    },
}

COLLECTIONS = {
    "bukhari": {
        "arabic": "ara-bukhari.txt",
        "translation": "eng-bukhari.txt",
        "collection_id": "bukhari_fawaz_en",
        "name_en": "Sahih al-Bukhari — English (Muhsin Khan)",
        "translator": "Muhsin Khan",
        "records": 7580,
    },
    "muslim": {
        "arabic": "ara-muslim.txt",
        "translation": "eng-muslim.txt",
        "collection_id": "muslim_fawaz_en",
        "name_en": "Sahih Muslim — English (Abdul Hamid Siddiqui)",
        "translator": "Abdul Hamid Siddiqui",
        "records": 7360,
    },
}

ROW = re.compile(r"^([0-9]+(?:\.[0-9]+)?)\s*\|\s*(.*)$")


def git_blob_sha1(data: bytes) -> str:
    h = hashlib.sha1()
    h.update(f"blob {len(data)}\0".encode("ascii"))
    h.update(data)
    return h.hexdigest()


def download(path: str) -> bytes:
    req = urllib.request.Request(RAW_BASE + path, headers={"User-Agent": "Aaris-Quran-source-vendor/1"})
    with urllib.request.urlopen(req, timeout=120) as response:
        return response.read()


def parsed_rows(path: Path) -> dict[str, str]:
    rows: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        match = ROW.match(line)
        if not match:
            continue
        number, text = match.group(1), match.group(2).strip()
        if not text or number in rows:
            raise ValueError(f"{path.name}: duplicate/empty record {number}")
        rows[number] = text
    return rows


def trailing_metadata(path: Path) -> dict:
    text = path.read_text(encoding="utf-8-sig")
    start = text.rfind("\n{")
    if start < 0:
        raise ValueError(f"{path.name}: trailing source metadata missing")
    return json.loads(text[start + 1 :])


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    hashes = {}
    for name, spec in FILES.items():
        data = download(spec["path"])
        actual = git_blob_sha1(data)
        if actual != spec["blob"]:
            raise ValueError(f"{name}: upstream blob mismatch {actual} != {spec['blob']}")
        target = OUT / name
        target.write_bytes(data)
        hashes[name] = hashlib.sha256(data).hexdigest()

    inventory = {}
    for collection, spec in COLLECTIONS.items():
        ar_path = OUT / spec["arabic"]
        en_path = OUT / spec["translation"]
        ar = parsed_rows(ar_path)
        en = parsed_rows(en_path)
        if set(ar) != set(en):
            only_ar = sorted(set(ar) - set(en))[:10]
            only_en = sorted(set(en) - set(ar))[:10]
            raise ValueError(
                f"{collection}: Arabic/English record IDs differ; "
                f"Arabic-only={only_ar}, English-only={only_en}"
            )
        if len(ar) != spec["records"]:
            raise ValueError(f"{collection}: expected {spec['records']} aligned records, found {len(ar)}")

        meta = trailing_metadata(en_path)
        if meta.get("book") != collection or meta.get("language") != "English":
            raise ValueError(f"{collection}: upstream translation metadata identity mismatch")
        if meta.get("author") != spec["translator"]:
            raise ValueError(
                f"{collection}: translator changed: expected {spec['translator']!r}, "
                f"found {meta.get('author')!r}"
            )

        inventory[collection] = {
            **spec,
            "arabic_git_blob_sha1": FILES[spec["arabic"]]["blob"],
            "translation_git_blob_sha1": FILES[spec["translation"]]["blob"],
            "arabic_sha256": hashes[spec["arabic"]],
            "translation_sha256": hashes[spec["translation"]],
            "first_ids": list(ar)[:5],
            "last_ids": list(ar)[-5:],
            "identity_gate": "Exact record-id parity within this edition; no fuzzy mapping to Open-Hadith-Data.",
        }

    source = {
        "schema": 1,
        "upstream_repository": UPSTREAM_REPO,
        "upstream_commit": UPSTREAM_COMMIT,
        "source_ref": "1",
        "license_file": "LICENSE",
        "license_git_blob_sha1": FILES["LICENSE"]["blob"],
        "license_sha256": hashes["LICENSE"],
        "scope": "Separate translated editions; never overwrite or attach to the Open-Hadith-Data numbering spine.",
        "collections": inventory,
    }
    (OUT / "SOURCE.json").write_text(
        json.dumps(source, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({
        key: {"records": value["records"], "translator": value["translator"]}
        for key, value in inventory.items()
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
