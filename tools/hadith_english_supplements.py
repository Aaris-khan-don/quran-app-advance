"""Fail-closed, network-free readers for supplemental English source snapshots.

Source acquisition is a separate maintainer action. This module never downloads data and
validates every archived row, including rows that an earlier translation will supersede.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from pathlib import Path

from hadeethenc_core_links import match_identity

ROOT = Path(__file__).resolve().parents[1]
GURGUTAN = ROOT / "source-vault/hadith/gurgutan-sunnah-ar-en/ahmad-darimi-en"
CTAN_PARALLEL = ROOT / "source-vault/hadith/ctan-hadith/en-parallel-exact"
IBNMAJAH_COMPLETION = ROOT / "source-vault/hadith/ibnmajah-completion/en"
IBNMAJAH_COMPLETION_SHA256 = "30d27ccc549d0bb7de532a90f97fcdb546cf1bf4018397e095eddd50a2037824"
DATASET = "gurgutan/sunnah_ar_en_dataset"
REVISION = "a498ab95ef469a0573b7c8255882cfc90aeb5c3d"
DATA_SHA = "0f0fe24dde26c0f531cae220f5160865022cfd0d63acaf9a4166c6b55ef50a61"
CARD_SHA = "a90df98048bc1f6262b38907237da329eb6c32a9a62f589b021d36147c06d07d"


def digest_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def digest_text(value: str) -> str:
    return digest_bytes(value.encode("utf-8"))


def checked_file(directory: Path, name: str, expected: str) -> Path:
    path = (directory / name).resolve()
    if directory.resolve() not in path.parents or not path.is_file():
        raise ValueError(f"Missing or unsafe supplemental source path: {name}")
    if not re.fullmatch(r"[0-9a-f]{64}", str(expected or "")):
        raise ValueError(f"Missing supplemental source checksum: {name}")
    if digest_bytes(path.read_bytes()) != expected:
        raise ValueError(f"Supplemental source checksum mismatch: {path}")
    return path


def load_gurgutan(core_path: Path, core_records: dict, directory: Path = GURGUTAN) -> dict:
    from hadith_translation_identity import sufficient_uniqueness_margin, verify_pair

    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    if (manifest.get("schema") != 1 or manifest.get("provider") != DATASET
            or manifest.get("provider_revision") != REVISION
            or manifest.get("source_file_sha256") != DATA_SHA
            or manifest.get("source_file_bytes") != 16684525
            or manifest.get("dataset_card_sha256") != CARD_SHA
            or manifest.get("runtime_network_required") is not False
            or manifest.get("normal_build_network_required") is not False
            or manifest.get("license_declaration") != "MIT (dataset card)"
            or manifest.get("collections") != {"ahmad": 1337, "darimi": 0}):
        raise ValueError("Unsupported pinned gurgutan snapshot")
    checked_file(directory, "DATASET_CARD.md", CARD_SHA)
    diagnostics_path = checked_file(directory, "source-diagnostics.json", manifest["source_diagnostics_sha256"])
    rows_path = checked_file(directory, "translations.jsonl", manifest["translations_sha256"])
    if not (directory / "README.md").is_file():
        raise ValueError("Missing gurgutan snapshot documentation")
    checked_file(core_path, "SOURCE.json", manifest["core_source_sha256"])
    inventory = json.loads((core_path / "SOURCE.json").read_text(encoding="utf-8"))
    if manifest.get("core_upstream_commit") != inventory["upstream_commit"]:
        raise ValueError("gurgutan snapshot targets a different Arabic edition")
    files = manifest.get("core_files")
    if not isinstance(files, list) or not files:
        raise ValueError("Missing gurgutan Arabic source file provenance")
    for file in files:
        checked_file(core_path, file["path"], file["sha256"])

    diagnostics = manifest.get("source_diagnostics", {})
    if json.loads(diagnostics_path.read_text(encoding="utf-8")).get("counts") != diagnostics:
        raise ValueError("gurgutan source diagnostic evidence mismatch")
    expected = {"ahmad": (1374, 0, 15, 1359), "darimi": (3406, 0, 3406, 0)}
    for cid, counts in expected.items():
        actual = diagnostics.get(cid, {})
        observed = tuple(actual.get(k) for k in
                         ("selected_rows", "empty_arabic_rows", "empty_english_rows", "usable_rows"))
        if observed != counts:
            raise ValueError(f"Pinned {cid} bilingual-source diagnostics changed: {observed}")

    records = {"ahmad": {}, "darimi": {}}
    core_identity_counts = {
        cid: Counter(match_identity(text) for text in core_records[cid].values())
        for cid in records
    }
    source_ids = set()
    with rows_path.open(encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, 1):
            if not line.strip():
                continue
            row = json.loads(line)
            cid = row.get("collection")
            number = str(row.get("core_record_number", ""))
            text = row.get("text")
            arabic = row.get("source_arabic")
            evidence = row.get("verification", {})
            uid = row.get("source_hadith_uid")
            if (cid not in records or row.get("language") != "en"
                    or row.get("source") != DATASET or row.get("source_revision") != REVISION
                    or row.get("source_book_id") != 8
                    or row.get("source_book_title_en") != "Musnad Ahmad ibn Hanbal"
                    or type(row.get("source_dataset_line")) is not int or row["source_dataset_line"] < 1
                    or not re.fullmatch(r"[1-9][0-9]*", number)
                    or number not in core_records[cid] or number in records[cid]
                    or not isinstance(text, str) or not text.strip()
                    or not isinstance(arabic, str) or not arabic.strip()
                    or type(uid) is not int or uid < 1 or uid in source_ids
                    or digest_text(text) != evidence.get("translation_sha256")
                    or digest_text(match_identity(arabic)) != evidence.get("source_arabic_sha256")
                    or digest_text(match_identity(core_records[cid][number]))
                        != evidence.get("core_arabic_sha256")
                    or digest_text(row.get("source_narrator_en", ""))
                        != evidence.get("source_narrator_sha256")):
                raise ValueError(f"Invalid/duplicate gurgutan bilingual evidence at row {line_no}")
            metrics = verify_pair(arabic, core_records[cid][number])
            if metrics is None or metrics.get("method") != evidence.get("arabic_match_method"):
                raise ValueError(f"gurgutan Arabic identity failed at {cid}:{number}")
            if metrics != evidence.get("arabic_match_metrics"):
                raise ValueError(f"gurgutan Arabic match evidence drift at {cid}:{number}")
            if metrics["method"] == "exact":
                if core_identity_counts[cid][match_identity(arabic)] != 1:
                    raise ValueError(f"Ambiguous gurgutan exact identity at {cid}:{number}")
            elif not sufficient_uniqueness_margin(evidence.get("arabic_match_margin")):
                raise ValueError(f"Ambiguous gurgutan lexical identity at {cid}:{number}")
            source_ids.add(uid)
            row["source_record_number"] = str(uid)
            row["source_ref"] = (
                f"{DATASET} · English source translation · dataset declares MIT"
                f" · revision {REVISION} · source UID {uid}"
                f" · source book record {row['source_hadith_book_id']}"
                + (f" · source narrator introduction: {row['source_narrator_en']}"
                   if row.get("source_narrator_en") else "")
                + f" · verified local {cid} Arabic identity {number}"
                f" · https://huggingface.co/datasets/{DATASET}/tree/{REVISION}"
            )
            records[cid][number] = row
    actual = {cid: len(rows) for cid, rows in records.items()}
    if actual != manifest["collections"] or sum(actual.values()) != manifest["translation_record_count"]:
        raise ValueError("gurgutan frozen translation count mismatch")
    if actual["darimi"] != 0:
        raise ValueError("Pinned source has no Darimi English; refusing invented translations")
    return {
        "key": "gurgutan", "path": directory, "manifest": manifest, "records": records,
        "metadata_files": ["manifest.json", "README.md", "DATASET_CARD.md", "source-diagnostics.json"],
        "license_file": "DATASET_CARD.md",
        "redistribution_basis": (
            "gurgutan/sunnah_ar_en_dataset: pinned dataset card declares MIT; unchanged English "
            "from the same archived Arabic-English row is installed only after strict Arabic "
            "identity verification, and only when higher-priority English is absent. The card's "
            "bilingual description is not evidence of Darimi English: all its 3,406 fields are empty."
        ),
    }


def load_ctan_parallel(core_path: Path, core_records: dict, directory: Path = CTAN_PARALLEL) -> dict:
    from ctan_parallel_identity import NORMALIZATION_VERSION, parallel_narration_identity

    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    archive_sha = "3e8588b67dcf1766b6648042e2625df83807ef4ac8f418e06bbdf050f065cd1d"
    readme_sha = "f021abfe5d3045069bd37ddd43e772665993586b1d6f9f47e229368d71f30633"
    if (manifest.get("schema") != 1 or manifest.get("provider") != "CTAN parallel narration English"
            or manifest.get("package_version") != "1.1.0"
            or manifest.get("translation_kind") != "parallel_narration_english"
            or manifest.get("normalization_version") != NORMALIZATION_VERSION
            or manifest.get("source_archive_sha256") != archive_sha
            or manifest.get("source_readme_sha256") != readme_sha
            or manifest.get("runtime_network_required") is not False
            or manifest.get("normal_build_network_required") is not False
            or manifest.get("license_declaration") !=
                "Hadith text data (.def files): Public domain (source: The Unlicense)"
            or manifest.get("collections") != {"ahmad": 169, "darimi": 12}):
        raise ValueError("Unsupported CTAN exact parallel-narration snapshot")
    checked_file(directory, "SOURCE_README.md", readme_sha)
    checked_file(directory, "LICENSE-EVIDENCE.md", manifest["license_evidence_sha256"])
    rows_path = checked_file(directory, "translations.jsonl", manifest["translations_sha256"])
    checked_file(core_path, "SOURCE.json", manifest["core_source_sha256"])
    inventory = json.loads((core_path / "SOURCE.json").read_text(encoding="utf-8"))
    if manifest.get("core_upstream_commit") != inventory["upstream_commit"]:
        raise ValueError("CTAN parallel snapshot targets a different Arabic edition")
    if not manifest.get("core_files") or not (directory / "README.md").is_file():
        raise ValueError("CTAN parallel snapshot provenance is incomplete")
    for file in manifest["core_files"]:
        checked_file(core_path, file["path"], file["sha256"])
    allowed_sources = {"bukhari", "muslim", "abudawud", "tirmidhi", "nasai", "ibnmajah", "malik"}
    records = {"ahmad": {}, "darimi": {}}
    for line_no, line in enumerate(rows_path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        row = json.loads(line)
        cid, number = row.get("collection"), str(row.get("core_record_number", ""))
        source_cid, source_number = row.get("source_collection"), str(row.get("source_record_number", ""))
        evidence = row.get("verification", {})
        if (cid not in records or number not in core_records[cid] or number in records[cid]
                or row.get("language") != "en" or not str(row.get("text", "")).strip()
                or row.get("translation_kind") != "parallel_narration_english"
                or row.get("source") != "CTAN parallel narration English"
                or row.get("source_package_version") != "1.1.0"
                or row.get("source_archive_sha256") != archive_sha
                or source_cid not in allowed_sources or not re.fullmatch(r"[1-9][0-9]*[a-z]?", source_number)
                or not re.fullmatch(r"[0-9a-f]{64}", str(row.get("source_file_sha256", "")))
                or evidence.get("match_method") != "parallel_complete_narration_exact"
                or evidence.get("normalization_version") != NORMALIZATION_VERSION
                or digest_text(row["text"]) != evidence.get("translation_sha256")
                or digest_text(match_identity(row.get("source_arabic", ""))) != evidence.get("source_arabic_sha256")
                or digest_text(match_identity(core_records[cid][number])) != evidence.get("core_arabic_sha256")
                or match_identity(row.get("target_arabic", "")) != match_identity(core_records[cid][number])):
            raise ValueError(f"Invalid CTAN parallel evidence at row {line_no}")
        source_shared = parallel_narration_identity(row["source_arabic"])
        core_shared = parallel_narration_identity(core_records[cid][number])
        if (not source_shared or source_shared != core_shared or source_shared != row.get("shared_arabic")
                or digest_text(source_shared) != evidence.get("shared_arabic_sha256")):
            raise ValueError(f"Incomplete/mismatched parallel Arabic narration at {cid}:{number}")
        expected_note = (
            f"English of the same Arabic narration in {source_cid} {source_number}; "
            f"outer chain differs; not an {cid}-edition translation."
        )
        if row.get("display_note") != expected_note:
            raise ValueError(f"CTAN parallel translation lost its source distinction at {cid}:{number}")
        row["source_number"] = source_number
        row["source_record_number"] = source_cid + "-" + source_number
        row["source_ref"] = (
            "CTAN parallel narration · " + expected_note
            + " · Exact complete Arabic narration and final narrator match; no grade transferred."
            + " · CTAN hadith v1.1.0; text data declared Public Domain · https://ctan.org/pkg/hadith"
        )
        records[cid][number] = row
    actual = {cid: len(rows) for cid, rows in records.items()}
    if actual != manifest["collections"] or sum(actual.values()) != manifest["translation_record_count"]:
        raise ValueError("CTAN parallel translation count mismatch")
    return {
        "key": "ctan-parallel", "path": directory, "manifest": manifest, "records": records,
        "metadata_files": ["manifest.json", "README.md", "SOURCE_README.md", "LICENSE-EVIDENCE.md"],
        "license_file": "LICENSE-EVIDENCE.md",
        "redistribution_basis": (
            "CTAN parallel narrations: unchanged published English with exact complete Arabic "
            "narration and named final-narrator equality; different outer chains remain explicitly "
            "labelled, source collection/number retained, and source grades never transferred. "
            "CTAN's pinned source README declares its text data Public Domain (The Unlicense)."
        ),
    }


def load_ibnmajah_completion(
    core_path: Path, core_records: dict, directory: Path = IBNMAJAH_COMPLETION
) -> dict:
    """Load the focused 36-row Ibn Majah completion overlay.

    The overlay is intentionally last in source priority. Most rows preserve or boundary-split
    Public-Domain CTAN/Fawaz English. A small, explicitly labelled subset is an AI-assisted literal
    editorial rendering for edition-only continuations/gaps. No row is allowed unless the archived
    local Arabic is still the exact normalized identity of the pinned target record.
    """
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    rows_path = directory / "translations.jsonl"
    readme_path = directory / "README.md"
    expected_numbers = {
        "43","72","316","444","588","826","839","1094","1215","1430","1448",
        "1619","1620","1642","1726","1918","1919","1945","2070","2071","2481",
        "2488","2532","2612","2686","2687","2713","2811","2843","2844","3432",
        "3574","3575","3577","4227","4303",
    }
    allowed_origins = {
        "ctan-public-domain",
        "mixed-public-domain-and-ai-literal",
        "ai-literal-crosschecked",
    }
    if (
        manifest.get("schema") != 1
        or manifest.get("provider") != "Aaris Ibn Majah completion overlay"
        or manifest.get("collection") != "ibnmajah"
        or manifest.get("language") != "en"
        or manifest.get("runtime_network_required") is not False
        or manifest.get("normal_build_network_required") is not False
        or int(manifest.get("record_count") or 0) != 36
        or int(manifest.get("expected_core_record_count") or 0) != 4332
        or set(map(str, manifest.get("completion_record_numbers") or [])) != expected_numbers
        or manifest.get("translations_sha256") != IBNMAJAH_COMPLETION_SHA256
        or not readme_path.is_file()
        or not rows_path.is_file()
        or digest_bytes(rows_path.read_bytes()) != IBNMAJAH_COMPLETION_SHA256
    ):
        raise ValueError("Unsupported or corrupted Ibn Majah completion snapshot")

    primary = manifest.get("primary_source") or {}
    if (
        primary.get("provider") != "CTAN hadith package"
        or primary.get("package_version") != "1.1.0"
        or primary.get("source_archive_sha256")
            != "3e8588b67dcf1766b6648042e2625df83807ef4ac8f418e06bbdf050f065cd1d"
        or primary.get("license_declaration")
            != "Hadith text data (.def files): Public domain (source: The Unlicense)"
    ):
        raise ValueError("Ibn Majah completion lost its pinned primary-source evidence")

    records = {"ibnmajah": {}}
    seen = set()
    actual_origins = Counter()
    for line_no, raw in enumerate(rows_path.read_text(encoding="utf-8").splitlines(), 1):
        if not raw.strip():
            continue
        row = json.loads(raw)
        number = str(row.get("core_record_number") or "")
        text = str(row.get("text") or "").strip()
        local_arabic = str(row.get("local_arabic") or "").strip()
        origin = str(row.get("origin") or "")
        source_numbers = row.get("source_record_numbers")
        mapping = str(row.get("mapping") or "")
        if (
            row.get("collection") != "ibnmajah"
            or row.get("language") != "en"
            or number not in expected_numbers
            or number in seen
            or number not in core_records["ibnmajah"]
            or not text
            or len(text) < 20
            or not local_arabic
            or match_identity(local_arabic) != match_identity(core_records["ibnmajah"][number])
            or origin not in allowed_origins
            or not mapping
            or not isinstance(source_numbers, list)
            or not source_numbers
            or any(not str(value).strip() for value in source_numbers)
        ):
            raise ValueError(f"Invalid Ibn Majah completion evidence at row {line_no}")

        row["verification"] = {
            "core_arabic_sha256": digest_text(match_identity(core_records["ibnmajah"][number])),
            "translation_sha256": digest_text(text),
            "mapping": mapping,
            "origin": origin,
        }
        row["source_record_number"] = "+".join(map(str, source_numbers))
        if origin == "ctan-public-domain":
            source_label = "CTAN hadith v1.1.0 Public-Domain English"
        elif origin == "mixed-public-domain-and-ai-literal":
            source_label = (
                "CTAN/Fawaz Public-Domain English plus explicit AI-assisted literal edition continuation"
            )
        else:
            source_label = (
                "AI-assisted literal English derived from pinned local Arabic; Sunnah.com record-page "
                "cross-check; not attributed to a named translator"
            )
        cleanup = str(row.get("editorial_cleanup") or "").strip()
        if cleanup and cleanup not in {
            "paragraph-and-punctuation-normalized",
            "source-truncation-repaired-from-pinned-arabic",
        }:
            raise ValueError(f"Unsupported Ibn Majah editorial cleanup at row {line_no}")
        row["source_ref"] = (
            f"Ibn Majah completion overlay · {source_label}"
            f" · mapping {mapping} · source record(s) {row['source_record_number']}"
            f" · verified local Ibn Majah Arabic identity {number}"
            + (f" · editorial cleanup: {cleanup}" if cleanup else "")
        )
        records["ibnmajah"][number] = row
        seen.add(number)
        actual_origins[origin] += 1

    if seen != expected_numbers or len(records["ibnmajah"]) != 36:
        raise ValueError("Ibn Majah completion record set changed")
    if dict(actual_origins) != manifest.get("origin_counts"):
        raise ValueError("Ibn Majah completion origin counts changed")

    return {
        "key": "ibnmajah-completion",
        "path": directory,
        "manifest": {
            **manifest,
            "collections": {"ibnmajah": 36},
        },
        "records": records,
        "metadata_files": ["manifest.json", "README.md"],
        "license_file": "README.md",
        "redistribution_basis": (
            "Ibn Majah completion: Public-Domain CTAN/Fawaz wording is retained where available; "
            "edition-only continuations/gaps use explicitly labelled AI-assisted literal editorial "
            "English derived from the pinned local Arabic and are never attributed to a named "
            "translator. Every row is fallback-only and exact-target-Arabic verified."
        ),
    }


def load_supplements(core_path: Path, core_records: dict) -> list[dict]:
    """Order is explicit and stable; a later source can never replace an earlier one."""
    return [
        load_gurgutan(core_path, core_records),
        load_ctan_parallel(core_path, core_records),
        load_ibnmajah_completion(core_path, core_records),
    ]
