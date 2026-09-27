#!/usr/bin/env python3
"""Prepare the vendored Open-Hadith-Data Arabic corpus for Aaris.

This tool is deliberately network-free. It verifies the archived plain and vocalized upstream CSVs,
matches every narration by number and wording, imports the published vocalization, and writes a
SHA-256 locked manifest consumable by build_hadith.py. The plain CSVs are identity checks only;
they must never silently become the displayed text again.

It never invents books, chapters, translations, grades or commentary. When the separately
hash-locked official HadeethEnc snapshot is present, it appends that translated encyclopedia as
its own evidence collection rather than guessing one-to-one mappings onto the core-nine corpus.
"""
import argparse
import csv
import gzip
import hashlib
import json
import re
import shutil
from pathlib import Path
from hadeethenc_source import prepare as prepare_hadeethenc
from hadeethenc_core_links import (
    match_identity, resolve_core_links, resolve_global_identity_links,
    resolve_repeated_exact_links, verified_candidates, verified_translation_rows,
)
from hadith_english_supplements import load_supplements

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = ROOT / "source-vault" / "hadith" / "open-hadith-data"
DEFAULT_OUTPUT = ROOT / "build" / "generated" / "hadith-source"
CATALOG = ROOT / "tools" / "hadith-catalog.json"
SUNNAH_SAMPLE = ROOT / "source-vault" / "hadith" / "sunnah-official-sample" / "bukhari-en"
ISLAMHOUSE_MUSLIM = ROOT / "source-vault" / "hadith" / "islamhouse" / "muslim-en"
CTAN_HADITH = ROOT / "source-vault" / "hadith" / "ctan-hadith" / "en-core"
VOWEL_MARKS = re.compile(r"[\u064b-\u0652\u0670]")


def display_text(value):
    """Only remove upstream layout markers/extra spaces, never letters or vowel marks."""
    return re.sub(r"\s+", " ", value.replace("\u200f", "")).strip()


def plain_identity(value):
    # Deliberately stricter than search: no folding hamza, alef, ya, punctuation or word order.
    return VOWEL_MARKS.sub("", display_text(value))


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def source_paths(source: Path, local_name: str):
    candidate = source / local_name
    if candidate.is_file():
        return [candidate]
    if candidate.is_dir():
        parts = sorted(p for p in candidate.iterdir() if p.is_file())
        if not parts:
            raise ValueError(f"No source parts found in {candidate}")
        return parts
    raise ValueError(f"Missing vendored source: {candidate}")


def git_blob_sha1(paths):
    total = sum(p.stat().st_size for p in paths)
    h = hashlib.sha1()
    h.update(f"blob {total}\0".encode("ascii"))
    for path in paths:
        with path.open("rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                h.update(chunk)
    return h.hexdigest()


def verify_vocalized(source, definition):
    meta = definition.get("vocalized")
    if not isinstance(meta, dict):
        raise ValueError("Missing vocalized source; refusing to fall back to plain Arabic")
    path = source / meta["local"]
    if sha256(path) != meta["compressed_sha256"]:
        raise ValueError(f"Vocalized archive checksum mismatch: {path}")
    size = int(meta["uncompressed_bytes"])
    blob = hashlib.sha1(f"blob {size}\0".encode("ascii"))
    digest = hashlib.sha256()
    actual_size = 0
    with gzip.open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            blob.update(chunk)
            digest.update(chunk)
            actual_size += len(chunk)
    if (actual_size != size or blob.hexdigest() != meta["git_blob_sha1"]
            or digest.hexdigest() != meta["sha256"]):
        raise ValueError(f"Vocalized CSV does not reconstruct pinned upstream bytes: {path}")
    return path


def plain_records(paths):
    records = {}
    for row in csv.reader(joined_lines(paths), strict=True):
        if not row or all(not v.strip() for v in row):
            continue
        if len(row) != 2 or not re.fullmatch(r"[0-9]+", row[0].strip()):
            raise ValueError("Malformed plain Arabic identity source")
        number = row[0].strip()
        if number in records or not row[1].strip():
            raise ValueError(f"Duplicate/empty plain Arabic identity: {number}")
        records[number] = display_text(row[1])
    return records


def vocalized_records(path, columns, baseline):
    seen = set()
    with gzip.open(path, "rt", encoding="utf-8-sig", newline="") as f:
        for row_no, row in enumerate(csv.reader(f, strict=True), 1):
            if not row or all(not v.strip() for v in row):
                continue
            if len(row) != columns:
                raise ValueError(f"{path.name}: wrong column count at row {row_no}")
            number, arabic = row[0].strip(), display_text(row[1])
            if number in seen or not re.fullmatch(r"[0-9]+", number):
                raise ValueError(f"{path.name}: duplicate/invalid record {number!r}")
            if not VOWEL_MARKS.search(arabic):
                raise ValueError(f"{path.name}:{number}: source vowel marks missing")
            if plain_identity(arabic) != baseline.get(number):
                raise ValueError(f"{path.name}:{number}: vocalized wording differs from plain identity")
            seen.add(number)
            # Column 3, where present, is Arabic commentary, NOT a translation or narration.
            yield number, arabic
    if seen != set(baseline):
        raise ValueError(f"{path.name}: plain/vocalized record coverage differs")


def joined_lines(paths):
    """Yield logical text lines without inserting bytes at split-part boundaries."""
    pending = ""
    first = True
    for path in paths:
        with path.open("r", encoding="utf-8-sig" if first else "utf-8", newline="") as f:
            first = False
            while True:
                chunk = f.read(1024 * 1024)
                if not chunk:
                    break
                pending += chunk
                while True:
                    nl = pending.find("\n")
                    if nl < 0:
                        break
                    yield pending[: nl + 1]
                    pending = pending[nl + 1 :]
    if pending:
        yield pending


def compact(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def load_catalog():
    data = json.loads(CATALOG.read_text(encoding="utf-8"))
    return {item["id"]: item for item in data["collections"]}


def load_sunnah_official_sample():
    """Load the already-acquired source-vault snapshot; never contact the network."""
    manifest_path = SUNNAH_SAMPLE / "manifest.json"
    records_path = SUNNAH_SAMPLE / "translations.jsonl"
    readme_path = SUNNAH_SAMPLE / "README.md"
    if not manifest_path.is_file() or not records_path.is_file() or not readme_path.is_file():
        raise ValueError("Checked-in Sunnah official sample snapshot is incomplete")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if (
        manifest.get("schema") != 1
        or manifest.get("provider") != "Sunnah.com official API repository sample database"
        or manifest.get("collection") != "bukhari"
        or manifest.get("language") != "en"
        or manifest.get("runtime_network_required") is not False
        or manifest.get("normal_build_network_required") is not False
    ):
        raise ValueError("Unsupported Sunnah official sample manifest")
    expected_hash = str(manifest.get("translations_sha256") or "")
    if not re.fullmatch(r"[0-9a-f]{64}", expected_hash) or sha256(records_path) != expected_hash:
        raise ValueError("Sunnah official sample translations checksum mismatch")
    commit = str(manifest.get("source_commit") or "")
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("Sunnah official sample has no pinned upstream commit")

    records = {}
    for line_no, raw in enumerate(records_path.read_text(encoding="utf-8").splitlines(), 1):
        if not raw.strip():
            continue
        row = json.loads(raw)
        if row.get("collection") != "bukhari" or row.get("language") != "en":
            raise ValueError(f"Sunnah official sample row {line_no} has unexpected scope")
        number = str(row.get("core_record_number") or "").strip()
        text = str(row.get("text") or "").strip()
        evidence = row.get("verification") or {}
        if (
            not re.fullmatch(r"\d+", number)
            or int(number) < 1
            or number in records
            or not text
            or hashlib.sha256(text.encode("utf-8")).hexdigest() != evidence.get("translation_sha256")
        ):
            raise ValueError(f"Invalid/duplicate Sunnah official sample row {line_no}")
        arabic_urn = row.get("arabic_urn")
        english_urn = row.get("english_urn")
        if not isinstance(arabic_urn, int) or not isinstance(english_urn, int):
            raise ValueError(f"Sunnah official sample row {line_no} has invalid URN evidence")
        records[number] = row

    if len(records) != int(manifest.get("translation_record_count") or 0):
        raise ValueError("Sunnah official sample row count mismatch")
    return manifest, records


def load_islamhouse_muslim():
    """Load the checked-in IslamHouse Sahih Muslim English snapshot; never use the network."""
    manifest_path = ISLAMHOUSE_MUSLIM / "manifest.json"
    records_path = ISLAMHOUSE_MUSLIM / "translations.jsonl"
    readme_path = ISLAMHOUSE_MUSLIM / "README.md"
    policy_path = ISLAMHOUSE_MUSLIM / "POLICY.md"
    if not all(path.is_file() for path in (manifest_path, records_path, readme_path, policy_path)):
        raise ValueError("Checked-in IslamHouse Muslim snapshot is incomplete")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if (
        manifest.get("schema") != 1
        or manifest.get("provider") != "IslamHouse.com"
        or manifest.get("collection") != "muslim"
        or manifest.get("language") != "en"
        or manifest.get("translator") != "AbdulHamid Siddiqui"
        or manifest.get("runtime_network_required") is not False
        or manifest.get("normal_build_network_required") is not False
    ):
        raise ValueError("Unsupported IslamHouse Muslim manifest")

    expected_hash = str(manifest.get("translations_sha256") or "")
    if not re.fullmatch(r"[0-9a-f]{64}", expected_hash) or sha256(records_path) != expected_hash:
        raise ValueError("IslamHouse Muslim translations checksum mismatch")
    for key in ("source_download_sha256", "bridge_english_sha256", "bridge_arabic_sha256"):
        if not re.fullmatch(r"[0-9a-f]{64}", str(manifest.get(key) or "")):
            raise ValueError(f"IslamHouse Muslim manifest missing valid {key}")
    for key in ("source_policy_commit", "bridge_commit"):
        if not re.fullmatch(r"[0-9a-f]{40}", str(manifest.get(key) or "")):
            raise ValueError(f"IslamHouse Muslim manifest missing valid {key}")

    records = {}
    for line_no, raw in enumerate(records_path.read_text(encoding="utf-8").splitlines(), 1):
        if not raw.strip():
            continue
        row = json.loads(raw)
        if (
            row.get("collection") != "muslim"
            or row.get("language") != "en"
            or row.get("translator") != "AbdulHamid Siddiqui"
        ):
            raise ValueError(f"IslamHouse Muslim row {line_no} has unexpected scope")
        number = str(row.get("core_record_number") or "").strip()
        text = str(row.get("text") or "").strip()
        verification = row.get("verification") or {}
        source_record = row.get("source_record") or {}
        if (
            not re.fullmatch(r"\d+", number)
            or int(number) < 1
            or number in records
            or not text
            or not isinstance(source_record.get("book"), int)
            or not isinstance(source_record.get("number"), int)
            or hashlib.sha256(text.encode("utf-8")).hexdigest()
                != verification.get("translation_sha256")
            or not re.fullmatch(r"[0-9a-f]{64}", str(verification.get("core_arabic_sha256") or ""))
        ):
            raise ValueError(f"Invalid/duplicate IslamHouse Muslim row {line_no}")
        records[number] = row

    if len(records) != int(manifest.get("translation_record_count") or 0):
        raise ValueError("IslamHouse Muslim row count mismatch")
    return manifest, records


def load_ctan_hadith():
    """Load the checked-in CTAN Public-Domain English snapshot; never use the network."""
    manifest_path = CTAN_HADITH / "manifest.json"
    records_path = CTAN_HADITH / "translations.jsonl"
    readme_path = CTAN_HADITH / "README.md"
    license_path = CTAN_HADITH / "LICENSE-EVIDENCE.md"
    if not all(path.is_file() for path in (manifest_path, records_path, readme_path, license_path)):
        raise ValueError("Checked-in CTAN Hadith snapshot is incomplete")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if (
        manifest.get("schema") != 1
        or manifest.get("provider") != "CTAN hadith package"
        or manifest.get("package") != "hadith"
        or manifest.get("package_version") != "1.1.0"
        or manifest.get("runtime_network_required") is not False
        or manifest.get("normal_build_network_required") is not False
        or manifest.get("license_declaration")
            != "Hadith text data (.def files): Public domain (source: The Unlicense)"
    ):
        raise ValueError("Unsupported CTAN Hadith manifest")
    expected_hash = str(manifest.get("translations_sha256") or "")
    if not re.fullmatch(r"[0-9a-f]{64}", expected_hash) or sha256(records_path) != expected_hash:
        raise ValueError("CTAN Hadith translations checksum mismatch")
    if not re.fullmatch(r"[0-9a-f]{64}", str(manifest.get("source_archive_sha256") or "")):
        raise ValueError("CTAN Hadith source archive hash missing")

    allowed = {"bukhari","muslim","abudawud","tirmidhi","nasai","ibnmajah","malik"}
    declared = manifest.get("collections") or {}
    if set(declared) != allowed:
        raise ValueError("CTAN Hadith manifest must declare exactly the seven pinned collections")
    records = {collection: {} for collection in declared}
    for line_no, raw in enumerate(records_path.read_text(encoding="utf-8").splitlines(), 1):
        if not raw.strip():
            continue
        row = json.loads(raw)
        collection = str(row.get("collection") or "")
        number = str(row.get("core_record_number") or "")
        text = str(row.get("text") or "")
        verification = row.get("verification") or {}
        if (
            collection not in records
            or row.get("language") != "en"
            or not re.fullmatch(r"\d+", number)
            or number in records[collection]
            or not text
            or hashlib.sha256(text.encode("utf-8")).hexdigest()
                != verification.get("translation_sha256")
            or not re.fullmatch(r"[0-9a-f]{64}", str(verification.get("core_arabic_sha256") or ""))
            or not str(row.get("source_record_number") or "").strip()
        ):
            raise ValueError(f"Invalid/duplicate CTAN Hadith row {line_no}")
        records[collection][number] = row

    expected = manifest.get("collections") or {}
    for collection in records:
        if len(records[collection]) != int(expected.get(collection) or 0):
            raise ValueError(f"CTAN Hadith {collection} row count mismatch")
    if sum(len(rows) for rows in records.values()) != int(manifest.get("translation_record_count") or 0):
        raise ValueError("CTAN Hadith total row count mismatch")
    return manifest, records


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    source = args.source.resolve()
    output = args.output.resolve()
    inventory_path = source / "SOURCE.json"
    license_path = source / "LICENSE"
    if not inventory_path.is_file() or not license_path.is_file():
        raise SystemExit("Vendored Hadith source is missing SOURCE.json or LICENSE")

    inventory = json.loads(inventory_path.read_text(encoding="utf-8"))
    if inventory.get("schema") != 2 or inventory.get("display_variant") != "upstream-vocalized":
        raise SystemExit("Vocalized inventory required; refusing an unvocalized fallback")
    upstream_commit = str(inventory.get("upstream_commit") or "").strip()
    if not re.fullmatch(r"[0-9a-f]{40}", upstream_commit):
        raise SystemExit("SOURCE.json has no valid pinned upstream commit")

    definitions = inventory.get("collections")
    if not isinstance(definitions, dict) or not definitions:
        raise SystemExit("SOURCE.json has no collection inventory")

    expected_ids = ["bukhari", "muslim", "nasai", "abudawud", "tirmidhi",
                    "ibnmajah", "malik", "ahmad", "darimi"]
    if set(definitions) != set(expected_ids):
        raise SystemExit("Open-Hadith-Data inventory must contain exactly the pinned nine collections")

    verified = {}
    resolved = {}
    vocalized = {}
    for key in ("upstream_license", "upstream_readme"):
        evidence = inventory[key]
        if git_blob_sha1([source / evidence["local"]]) != evidence["git_blob_sha1"]:
            raise SystemExit(f"Upstream attribution checksum mismatch: {key}")
    for collection_id in expected_ids:
        item = definitions[collection_id]
        paths = source_paths(source, str(item["local"]))
        actual = git_blob_sha1(paths)
        expected = str(item.get("git_blob_sha1") or "")
        if actual != expected:
            raise SystemExit(
                f"{collection_id}: vendored bytes do not reconstruct pinned upstream Git blob; "
                f"expected {expected}, got {actual}")
        resolved[collection_id] = paths
        vocalized[collection_id] = verify_vocalized(source, item)
        verified[collection_id] = {
            "upstream_path": item["path"],
            "git_blob_sha1": actual,
            "local_files": [str(p.relative_to(source)) for p in paths],
            "bytes": sum(p.stat().st_size for p in paths),
            "vocalized": item["vocalized"],
        }

    # HadeethEnc citations use a different numbering edition than Open-Hadith-Data.
    # Build the complete verified local Arabic corpus first, then resolve each cited HadeethEnc
    # narration inside the cited collection by deterministic Arabic lexical identity. The
    # reference number is retained as provenance only; it is never treated as our local id.
    core_translation_candidates, core_translation_source_stats = verified_candidates()
    core_records = {}
    for collection_id in expected_ids:
        baseline = plain_records(resolved[collection_id])
        core_records[collection_id] = dict(vocalized_records(
            vocalized[collection_id],
            definitions[collection_id]["vocalized"]["columns"],
            baseline,
        ))
    core_translation_links, core_translation_match_stats = resolve_core_links(
        core_translation_candidates, core_records
    )

    repeat_translation_links, repeat_translation_match_stats = resolve_repeated_exact_links(
        core_translation_candidates, core_records, core_translation_links
    )
    overlap = set(core_translation_links) & set(repeat_translation_links)
    if overlap:
        raise SystemExit(
            f"Repeated HadeethEnc linker attempted to overwrite cited links: {sorted(overlap)[:5]}"
        )
    core_translation_links = {**core_translation_links, **repeat_translation_links}

    all_translation_rows, all_translation_source_stats = verified_translation_rows()
    global_translation_links, global_translation_match_stats = resolve_global_identity_links(
        all_translation_rows, core_records, core_translation_links
    )
    overlap = set(core_translation_links) & set(global_translation_links)
    if overlap:
        raise SystemExit(
            f"Global HadeethEnc linker attempted to overwrite stronger links: {sorted(overlap)[:5]}"
        )
    core_translation_links = {**core_translation_links, **global_translation_links}
    core_translation_source_stats = {
        **core_translation_source_stats,
        **all_translation_source_stats,
    }
    core_translation_match_stats = {
        **core_translation_match_stats,
        **repeat_translation_match_stats,
        **global_translation_match_stats,
    }
    core_translation_counts = {
        collection_id: {"en": 0, "ur": 0, "hi": 0} for collection_id in expected_ids
    }
    core_translation_linked_records = len(core_translation_links)

    sunnah_sample_manifest, sunnah_sample_records = load_sunnah_official_sample()
    sunnah_sample_installed = 0
    sunnah_sample_overlap_with_hadeethenc = 0

    islamhouse_muslim_manifest, islamhouse_muslim_records = load_islamhouse_muslim()
    islamhouse_muslim_installed = 0
    islamhouse_muslim_overlap_with_hadeethenc = 0

    ctan_manifest, ctan_records = load_ctan_hadith()
    ctan_installed = {collection: 0 for collection in ctan_records}
    ctan_overlap_with_higher_priority = {collection: 0 for collection in ctan_records}

    # Supplemental snapshots are verified in full, including rows hidden by a stronger source.
    # They can only fill empty English slots; all existing source priorities remain intact.
    supplements = load_supplements(source, core_records)
    supplement_stats = {
        item["key"]: {
            "available_by_collection": item["manifest"]["collections"],
            "installed_by_collection": {cid: 0 for cid in item["records"]},
            "overlap_with_higher_priority": {cid: 0 for cid in item["records"]},
            "source": item["manifest"],
        } for item in supplements
    }

    if output.exists():
        shutil.rmtree(output)
    records_dir = output / "records"
    licenses_dir = output / "LICENSES"
    meta_dir = output / "META"
    records_dir.mkdir(parents=True)
    licenses_dir.mkdir()
    meta_dir.mkdir()

    shutil.copyfile(license_path, licenses_dir / "ODBL.txt")
    shutil.copyfile(inventory_path, meta_dir / "SOURCE.json")
    shutil.copyfile(source / "UPSTREAM_README.md", meta_dir / "UPSTREAM_README.md")
    shutil.copyfile(SUNNAH_SAMPLE / "manifest.json", meta_dir / "SUNNAH_OFFICIAL_SAMPLE.json")
    shutil.copyfile(SUNNAH_SAMPLE / "README.md", meta_dir / "SUNNAH_OFFICIAL_SAMPLE_README.md")
    shutil.copyfile(ISLAMHOUSE_MUSLIM / "manifest.json", meta_dir / "ISLAMHOUSE_MUSLIM.json")
    shutil.copyfile(ISLAMHOUSE_MUSLIM / "README.md", meta_dir / "ISLAMHOUSE_MUSLIM_README.md")
    shutil.copyfile(ISLAMHOUSE_MUSLIM / "POLICY.md", licenses_dir / "ISLAMHOUSE_POLICY.md")
    shutil.copyfile(CTAN_HADITH / "manifest.json", meta_dir / "CTAN_HADITH.json")
    shutil.copyfile(CTAN_HADITH / "README.md", meta_dir / "CTAN_HADITH_README.md")
    shutil.copyfile(CTAN_HADITH / "LICENSE-EVIDENCE.md", licenses_dir / "CTAN_HADITH_LICENSE.md")
    supplement_files = {}
    supplement_licenses = []
    for item in supplements:
        for name in item["metadata_files"]:
            relative = "META/" + item["key"] + "/" + name
            target = output / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(item["path"] / name, target)
            supplement_files[relative] = sha256(target)
        relative = "META/" + item["key"] + "/" + item["license_file"]
        supplement_licenses.append(relative)

    catalog = load_catalog()
    edition = "open-hadith-data-" + upstream_commit[:12]
    records_path = records_dir / "open-hadith-data.jsonl"
    counts = {}
    mark_counts = {}

    with records_path.open("w", encoding="utf-8", newline="\n") as out:
        for collection_id in expected_ids:
            item = catalog.get(collection_id)
            if not item:
                raise SystemExit(f"Catalog metadata missing for {collection_id}")
            out.write(compact({
                "type": "collection",
                "id": collection_id,
                "group": item.get("group") or "nine_books",
                "name_en": item["name_en"],
                "name_ar": item["name_ar"],
                "kind": item.get("kind") or "hadith",
                "edition": edition,
            }) + "\n")

            seen = set()
            count = 0
            first_number = None
            last_number = None
            marks = 0
            reader = core_records[collection_id].items()
            for number, arabic in reader:
                seen.add(number)
                marks += len(VOWEL_MARKS.findall(arabic))
                if first_number is None:
                    first_number = number
                last_number = number

                hid = f"H:{collection_id}:{edition}:0:{number}"
                linked = core_translation_links.get((collection_id, number))
                references = [
                    {"scheme": "open-hadith-data", "value": f"{collection_id}:{number}"}
                ]
                row = {
                    "type": "hadith",
                    "id": hid,
                    "collection_id": collection_id,
                    "book_id": None,
                    "chapter_id": None,
                    "record_number": number,
                    "record_kind": "hadith",
                    "arabic": arabic,
                    "source_ref": f"Open-Hadith-Data:{collection_id}:{number}",
                    "references": references,
                }
                if linked:
                    hadeethenc_id = linked["hadeethenc_id"]
                    references.append({"scheme": "hadeethenc-linked", "value": hadeethenc_id})
                    references.extend({
                        "scheme": "hadeethenc-source-reference",
                        "value": f"{collection_id}:{reference_number}",
                    } for reference_number in linked["reference_numbers"])
                    if "official-takhrij" in linked.get("collection_evidence", []):
                        references.append({
                            "scheme": "hadeethenc-takhrij-collection",
                            "value": collection_id,
                        })
                    editorial = []
                    for translation in linked["translations"]:
                        language = translation["language"]
                        revision = translation["revision"]
                        editorial.append({
                            "id": f"{hid}:T:{language}:hadeethenc:{hadeethenc_id}:{revision}",
                            "language": language,
                            "text": translation["text"],
                            "revision": revision,
                            "status": translation["status"],
                            "source_ref": (
                                translation["source_ref"]
                                + (
                                    f" · linked to {collection_id}:{number} by officially-cited "
                                    "collection repeated exact Arabic matn identity"
                                    if linked["match_method"] == "collection_repeat_exact"
                                    else (
                                        f" · linked to {collection_id}:{number} by global Arabic "
                                        + (
                                            "exact identity match"
                                            if linked["match_method"] == "global_exact"
                                            else "near-full exact span match"
                                        )
                                        if linked["match_method"].startswith("global_")
                                        else (
                                            f" · linked to {collection_id}:{number} by "
                                            + (
                                                "official-takhrij cited-collection "
                                                if (
                                                    "official-takhrij" in linked.get("collection_evidence", [])
                                                    and "reference-crosswalk" not in linked.get("collection_evidence", [])
                                                )
                                                else "reference-crosswalk cited-collection "
                                            )
                                            + f"cross-edition Arabic {linked['match_method']} match"
                                        )
                                    )
                                )
                            ),
                        })
                        core_translation_counts[collection_id][language] += 1
                    row["editorial_translations"] = editorial

                # Official Sunnah.com API sample English is a fallback only. Never duplicate or
                # override a HadeethEnc English translation already proven for this core record.
                sample = sunnah_sample_records.get(number) if collection_id == "bukhari" else None
                if sample is not None:
                    editorial = row.setdefault("editorial_translations", [])
                    if any(item.get("language") == "en" for item in editorial):
                        sunnah_sample_overlap_with_hadeethenc += 1
                    else:
                        evidence = sample["verification"]
                        # Re-verify that the acquired row was tied to this exact pinned core Arabic
                        # identity before it is allowed into the deterministic build.
                        core_hash = hashlib.sha256(
                            match_identity(arabic).encode("utf-8")
                        ).hexdigest()
                        if evidence.get("core_arabic_sha256") != core_hash:
                            raise ValueError(
                                f"Sunnah official sample core identity drift at Bukhari {number}"
                            )
                        commit = sunnah_sample_manifest["source_commit"]
                        english_urn = str(sample["english_urn"])
                        editorial.append({
                            "id": f"{hid}:T:en:sunnahsample:{english_urn}:{commit[:12]}",
                            "language": "en",
                            "text": sample["text"],
                            "revision": "sunnah-sample-" + commit[:12],
                            "status": "reviewed",
                            "source_ref": (
                                "Sunnah.com official API repository sample database"
                                f" · commit {commit} · English URN {english_urn}"
                                f" · paired Arabic URN {sample['arabic_urn']}"
                                f" · verified local Bukhari Arabic identity {number}"
                            ),
                        })
                        references.append({
                            "scheme": "sunnah-official-english-urn",
                            "value": english_urn,
                        })
                        sunnah_sample_installed += 1

                # IslamHouse Sahih Muslim English is another fallback-only layer. Preserve
                # HadeethEnc English whenever it already exists for this core record.
                muslim_sample = (
                    islamhouse_muslim_records.get(number) if collection_id == "muslim" else None
                )
                if muslim_sample is not None:
                    editorial = row.setdefault("editorial_translations", [])
                    if any(item.get("language") == "en" for item in editorial):
                        islamhouse_muslim_overlap_with_hadeethenc += 1
                    else:
                        verification = muslim_sample["verification"]
                        core_hash = hashlib.sha256(
                            match_identity(arabic).encode("utf-8")
                        ).hexdigest()
                        if verification.get("core_arabic_sha256") != core_hash:
                            raise ValueError(
                                f"IslamHouse Muslim core identity drift at Muslim {number}"
                            )
                        source_record = muslim_sample["source_record"]
                        source_tag = islamhouse_muslim_manifest["translations_sha256"][:12]
                        editorial.append({
                            "id": (
                                f"{hid}:T:en:islamhouse-muslim:"
                                f"{source_record['book']}:{source_record['number']}:{source_tag}"
                            ),
                            "language": "en",
                            "text": muslim_sample["text"],
                            "revision": "islamhouse-muslim-" + source_tag,
                            "status": "reviewed",
                            "source_ref": (
                                "IslamHouse.com · Sahih Muslim English"
                                " · translator AbdulHamid Siddiqui"
                                f" · source book {source_record['book']}"
                                f" · source number {source_record['number']}"
                                f" · verified local Muslim Arabic identity {number}"
                                f" · source {islamhouse_muslim_manifest['source_page']}"
                            ),
                        })
                        references.append({
                            "scheme": "islamhouse-muslim-en",
                            "value": f"{source_record['book']}:{source_record['number']}",
                        })
                        islamhouse_muslim_installed += 1

                # CTAN Public-Domain English is a lower-priority fallback across all seven
                # collections in the pinned CTAN package. Never duplicate or override an
                # already installed higher-priority English translation.
                ctan_sample = (
                    ctan_records.get(collection_id, {}).get(number)
                    if collection_id in ctan_records else None
                )
                if ctan_sample is not None:
                    editorial = row.setdefault("editorial_translations", [])
                    if any(item.get("language") == "en" for item in editorial):
                        ctan_overlap_with_higher_priority[collection_id] += 1
                    else:
                        verification = ctan_sample["verification"]
                        core_hash = hashlib.sha256(
                            match_identity(arabic).encode("utf-8")
                        ).hexdigest()
                        if verification.get("core_arabic_sha256") != core_hash:
                            raise ValueError(
                                f"CTAN Hadith core identity drift at {collection_id}:{number}"
                            )
                        source_number = str(ctan_sample["source_record_number"])
                        source_tag = ctan_manifest["translations_sha256"][:12]
                        editorial.append({
                            "id": (
                                f"{hid}:T:en:ctan-hadith:"
                                f"{source_number}:{source_tag}"
                            ),
                            "language": "en",
                            "text": ctan_sample["text"],
                            "revision": "ctan-hadith-" + source_tag,
                            "status": "reviewed",
                            "source_ref": (
                                "CTAN hadith package · Public Domain Hadith text data"
                                f" · package v{ctan_manifest['package_version']}"
                                f" · source record {source_number}"
                                f" · verified local {collection_id} Arabic identity {number}"
                                f" · source {ctan_manifest['source_page']}"
                            ),
                        })
                        references.append({
                            "scheme": "ctan-hadith-en",
                            "value": f"{collection_id}:{source_number}",
                        })
                        ctan_installed[collection_id] += 1
                for supplement in supplements:
                    sample = supplement["records"].get(collection_id, {}).get(number)
                    if sample is None:
                        continue
                    key = supplement["key"]
                    editorial = row.setdefault("editorial_translations", [])
                    if any(item.get("language") == "en" for item in editorial):
                        supplement_stats[key]["overlap_with_higher_priority"][collection_id] += 1
                        continue
                    core_hash = hashlib.sha256(match_identity(arabic).encode("utf-8")).hexdigest()
                    if core_hash != sample["verification"]["core_arabic_sha256"]:
                        raise ValueError(f"{key} Arabic identity drift at {collection_id}:{number}")
                    source_tag = supplement["manifest"]["translations_sha256"][:12]
                    source_number = str(sample["source_record_number"])
                    editorial.append({
                        "id": f"{hid}:T:en:{key}:{source_number}:{source_tag}",
                        "language": "en", "text": sample["text"],
                        "revision": key + "-" + source_tag,
                        "status": "reviewed", "source_ref": sample["source_ref"],
                    })
                    references.append({"scheme": key + "-en", "value": source_number})
                    supplement_stats[key]["installed_by_collection"][collection_id] += 1
                out.write(compact(row) + "\n")
                count += 1

            if count == 0:
                raise SystemExit(f"{collection_id}: no records parsed")

            definition = definitions[collection_id]
            expected_count = int(definition.get("expected_record_count") or 0)
            expected_first = str(definition.get("expected_first_record") or "")
            expected_last = str(definition.get("expected_last_record") or "")
            if expected_count and count != expected_count:
                raise SystemExit(
                    f"{collection_id}: record coverage mismatch; expected {expected_count}, got {count}")
            if expected_first and first_number != expected_first:
                raise SystemExit(
                    f"{collection_id}: first record mismatch; expected {expected_first}, got {first_number}")
            if expected_last and last_number != expected_last:
                raise SystemExit(
                    f"{collection_id}: last record mismatch; expected {expected_last}, got {last_number}")
            if expected_count and expected_first == "1" and expected_last == str(expected_count):
                missing = [str(n) for n in range(1, expected_count + 1) if str(n) not in seen]
                if missing:
                    preview = ", ".join(missing[:10])
                    raise SystemExit(
                        f"{collection_id}: contiguous record coverage has gaps: {preview}" +
                        (" …" if len(missing) > 10 else ""))

            counts[collection_id] = count
            mark_counts[collection_id] = marks

    files = {
        "records/open-hadith-data.jsonl": sha256(records_path),
        "LICENSES/ODBL.txt": sha256(licenses_dir / "ODBL.txt"),
        "META/SOURCE.json": sha256(meta_dir / "SOURCE.json"),
        "META/UPSTREAM_README.md": sha256(meta_dir / "UPSTREAM_README.md"),
        "META/SUNNAH_OFFICIAL_SAMPLE.json": sha256(meta_dir / "SUNNAH_OFFICIAL_SAMPLE.json"),
        "META/SUNNAH_OFFICIAL_SAMPLE_README.md": sha256(
            meta_dir / "SUNNAH_OFFICIAL_SAMPLE_README.md"
        ),
        "META/ISLAMHOUSE_MUSLIM.json": sha256(meta_dir / "ISLAMHOUSE_MUSLIM.json"),
        "META/ISLAMHOUSE_MUSLIM_README.md": sha256(meta_dir / "ISLAMHOUSE_MUSLIM_README.md"),
        "LICENSES/ISLAMHOUSE_POLICY.md": sha256(licenses_dir / "ISLAMHOUSE_POLICY.md"),
        "META/CTAN_HADITH.json": sha256(meta_dir / "CTAN_HADITH.json"),
        "META/CTAN_HADITH_README.md": sha256(meta_dir / "CTAN_HADITH_README.md"),
        "LICENSES/CTAN_HADITH_LICENSE.md": sha256(licenses_dir / "CTAN_HADITH_LICENSE.md"),
    }

    # HadeethEnc stays a distinct source collection. Its official ids align its language
    # workbooks safely; no fuzzy/textual join is allowed to mutate the core-nine records.
    files.update(supplement_files)
    hadeethenc = prepare_hadeethenc(output)
    files.update(hadeethenc["files"])
    counts[hadeethenc["collection_id"]] = hadeethenc["records"]
    mark_counts[hadeethenc["collection_id"]] = hadeethenc["vowel_marked_records"]
    versions = hadeethenc["versions"]
    source_versions = (
        upstream_commit + "; HadeethEnc " +
        ", ".join(f"{code}=v{versions[code]}" for code in ("ar", "en", "ur", "hi"))
    )
    content_version = (
        upstream_commit[:12] + "-he-" +
        "-".join(f"{code}{versions[code]}" for code in ("ar", "en", "ur", "hi"))
        + "-so" + sunnah_sample_manifest["source_commit"][:12]
        + "-ihm" + islamhouse_muslim_manifest["translations_sha256"][:12]
        + "-ctan" + ctan_manifest["translations_sha256"][:12]
        + "".join("-" + item["key"] + item["manifest"]["translations_sha256"][:12]
                  for item in supplements)
    )
    source_inventory = dict(verified)
    source_inventory["hadeethenc"] = {
        "provider": "HadeethEnc.com",
        "versions": versions,
        "translation_record_counts": hadeethenc["translation_counts"],
        "search_context_counts": hadeethenc["search_context_counts"],
        "withheld_translation_ids": hadeethenc["withheld_translation_ids"],
        "snapshot": hadeethenc["source_manifest"],
    }
    source_inventory["sunnah_official_sample"] = {
        "provider": sunnah_sample_manifest["provider"],
        "collection": "bukhari",
        "language": "en",
        "source_commit": sunnah_sample_manifest["source_commit"],
        "source_sha256": sunnah_sample_manifest["source_sha256"],
        "available_verified_rows": len(sunnah_sample_records),
        "installed_fallback_rows": sunnah_sample_installed,
        "overlap_with_hadeethenc_english": sunnah_sample_overlap_with_hadeethenc,
    }
    source_inventory["islamhouse_muslim"] = {
        "provider": islamhouse_muslim_manifest["provider"],
        "collection": "muslim",
        "language": "en",
        "translator": islamhouse_muslim_manifest["translator"],
        "source_download_sha256": islamhouse_muslim_manifest["source_download_sha256"],
        "translations_sha256": islamhouse_muslim_manifest["translations_sha256"],
        "available_verified_rows": len(islamhouse_muslim_records),
        "installed_fallback_rows": islamhouse_muslim_installed,
        "overlap_with_hadeethenc_english": islamhouse_muslim_overlap_with_hadeethenc,
    }
    source_inventory["ctan_hadith"] = {
        "provider": ctan_manifest["provider"],
        "package_version": ctan_manifest["package_version"],
        "license_declaration": ctan_manifest["license_declaration"],
        "source_archive_sha256": ctan_manifest["source_archive_sha256"],
        "translations_sha256": ctan_manifest["translations_sha256"],
        "available_verified_rows": ctan_manifest["collections"],
        "installed_fallback_rows": ctan_installed,
        "overlap_with_higher_priority_english": ctan_overlap_with_higher_priority,
    }
    source_inventory["supplemental_english"] = supplement_stats

    manifest = {
        "pack_id": "aaris-offline-hadith-evidence",
        "content_version": content_version,
        "source_name": "Open-Hadith-Data + HadeethEnc.com + Sunnah.com official API sample + IslamHouse Sahih Muslim English + CTAN hadith English"
            + "".join(" + " + item["manifest"]["provider"] for item in supplements),
        "source_version": (
            source_versions + "; Sunnah official sample="
            + sunnah_sample_manifest["source_commit"]
            + "; IslamHouse Muslim="
            + islamhouse_muslim_manifest["translations_sha256"][:16]
            + "; CTAN hadith=" + ctan_manifest["translations_sha256"][:16]
            + "".join("; " + item["key"] + "=" + item["manifest"]["translations_sha256"][:16]
                      for item in supplements)
        ),
        "redistribution_basis": (
            "Open-Hadith-Data: ODbL 1.0 / Database Contents License. "
            "HadeethEnc: official download/republication policy with unchanged source text, "
            "source/version attribution and current-version maintenance. "
            "Sunnah.com sample: pinned official public API repository sample database, used as "
            "a Bukhari English fallback only after paired-URN and local Arabic identity checks. "
            "IslamHouse Sahih Muslim English: official IslamHouse republication/offline-app policy; "
            "unchanged AbdulHamid Siddiqui text, pinned source/policy hashes, and deterministic "
            "cross-edition Arabic identity verification. "
            "CTAN hadith package: generated Hadith text data declared Public Domain (The Unlicense); "
            "English is installed only after same-row Arabic maps uniquely to the pinned local "
            "core across all seven CTAN-supported collections, with higher-priority English preserved. "
            + " ".join(item["redistribution_basis"] for item in supplements)
        ),
        "license_files": [
            "LICENSES/ODBL.txt",
            hadeethenc["license_file"],
            "LICENSES/ISLAMHOUSE_POLICY.md",
            "LICENSES/CTAN_HADITH_LICENSE.md",
        ] + supplement_licenses,
        "files": files,
        "required_collection_ids": expected_ids + [hadeethenc["collection_id"]],
        "exact_collection_set": True,
        "record_number_unique_within_collection": True,
        "require_catalog_complete": False,
        "runtime_network_required": False,
        "normal_build_network_required": False,
        "supplemental_english": supplement_stats,
        "language_coverage": ["ar", "en", "ur", "hi"],
        "require_vowel_marks_collection_ids": expected_ids,
        "vocalization": {
            "origin": "published-upstream",
            "generated": False,
            "display_cleanup": inventory["display_cleanup"],
            "records_with_vowel_marks": sum(counts[key] for key in expected_ids),
            "collection_vowel_mark_counts": mark_counts,
            "identity_check": "Open-Hadith-Data core-nine record numbers and words match the pinned plain edition after removing vowel marks and layout-only whitespace/RTL markers.",
        },
        "collection_record_counts": counts,
        "hadeethenc_translation_record_counts": hadeethenc["translation_counts"],
        "hadeethenc_search_context_counts": hadeethenc["search_context_counts"],
        "hadeethenc_withheld_translation_ids": hadeethenc["withheld_translation_ids"],
        "core_linked_translation_record_counts": core_translation_counts,
        "sunnah_official_sample_translation_record_count": len(sunnah_sample_records),
        "sunnah_official_sample_fallback_installed": sunnah_sample_installed,
        "sunnah_official_sample_overlap_with_hadeethenc": sunnah_sample_overlap_with_hadeethenc,
        "sunnah_official_sample_source": {
            "provider": sunnah_sample_manifest["provider"],
            "source_commit": sunnah_sample_manifest["source_commit"],
            "source_sha256": sunnah_sample_manifest["source_sha256"],
            "translations_sha256": sunnah_sample_manifest["translations_sha256"],
            "verification_policy": sunnah_sample_manifest["verification_policy"],
        },
        "islamhouse_muslim_translation_record_count": len(islamhouse_muslim_records),
        "islamhouse_muslim_fallback_installed": islamhouse_muslim_installed,
        "islamhouse_muslim_overlap_with_hadeethenc": islamhouse_muslim_overlap_with_hadeethenc,
        "islamhouse_muslim_source": {
            "provider": islamhouse_muslim_manifest["provider"],
            "translator": islamhouse_muslim_manifest["translator"],
            "source_page": islamhouse_muslim_manifest["source_page"],
            "source_download_sha256": islamhouse_muslim_manifest["source_download_sha256"],
            "source_policy_commit": islamhouse_muslim_manifest["source_policy_commit"],
            "bridge_commit": islamhouse_muslim_manifest["bridge_commit"],
            "bridge_english_sha256": islamhouse_muslim_manifest["bridge_english_sha256"],
            "bridge_arabic_sha256": islamhouse_muslim_manifest["bridge_arabic_sha256"],
            "translations_sha256": islamhouse_muslim_manifest["translations_sha256"],
            "verification_policy": islamhouse_muslim_manifest["verification_policy"],
        },
        "ctan_hadith_translation_record_count": ctan_manifest["translation_record_count"],
        "ctan_hadith_available_by_collection": ctan_manifest["collections"],
        "ctan_hadith_fallback_installed": ctan_installed,
        "ctan_hadith_overlap_with_higher_priority": ctan_overlap_with_higher_priority,
        "ctan_hadith_source": {
            "provider": ctan_manifest["provider"],
            "package_version": ctan_manifest["package_version"],
            "source_page": ctan_manifest["source_page"],
            "source_archive_sha256": ctan_manifest["source_archive_sha256"],
            "translations_sha256": ctan_manifest["translations_sha256"],
            "license_declaration": ctan_manifest["license_declaration"],
            "verification_policy": ctan_manifest["verification_policy"],
        },
        "hadeethenc_core_link_stats": {
            **core_translation_source_stats,
            **core_translation_match_stats,
            "linked_core_records": core_translation_linked_records,
            "match_policy": (
                "First lane: official HadeethEnc source provenance (machine crosswalk and/or "
                "the Arabic workbook takhrij field) restricts the collection, and local record "
                "numbers are resolved by deterministic Arabic lexical identity with a unique-match "
                "margin; foreign-edition reference numbers are provenance only. "
                "Second lane: within those same officially-cited collections, translations may "
                "propagate to repeated narrations only when the complete normalized HadeethEnc "
                "Arabic source (minimum 12 words) appears as one exact contiguous word sequence; "
                "collisions are quarantined and stronger links are never overwritten. "
                "Third lane: every remaining official translated HadeethEnc row may link across "
                "the core corpus only by complete normalized Arabic identity or a near-full exact "
                "contiguous span covering at least 92% of the longer narration. No fuzzy or "
                "semantic global mapping is permitted."
            ),
        },
        "source_inventory": source_inventory,
    }
    (output / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(json.dumps({
        "pack_id": manifest["pack_id"],
        "source_version": upstream_commit,
        "collections": len(counts),
        "records": sum(counts.values()),
        "counts": counts,
        "hadeethenc_translations": hadeethenc["translation_counts"],
        "hadeethenc_search_contexts": hadeethenc["search_context_counts"],
        "hadeethenc_withheld": hadeethenc["withheld_translation_ids"],
        "core_linked_translations": core_translation_counts,
        "sunnah_official_sample_fallback_installed": sunnah_sample_installed,
        "sunnah_official_sample_overlap_with_hadeethenc": sunnah_sample_overlap_with_hadeethenc,
        "islamhouse_muslim_fallback_installed": islamhouse_muslim_installed,
        "islamhouse_muslim_overlap_with_hadeethenc": islamhouse_muslim_overlap_with_hadeethenc,
        "ctan_hadith_fallback_installed": ctan_installed,
        "ctan_hadith_overlap_with_higher_priority": ctan_overlap_with_higher_priority,
        "hadeethenc_core_link_stats": manifest["hadeethenc_core_link_stats"],
        "output": str(output),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
