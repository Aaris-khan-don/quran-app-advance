#!/usr/bin/env python3
"""Acquire strict CTAN parallel-narration English candidates for Ahmad and Darimi.

Maintainer-only network acquisition. Normal Android/content builds never run this script.

The CTAN hadith package has Public-Domain Arabic+English rows for seven collections, but not
Musnad Ahmad or Sunan ad-Darimi. This tool may reuse an English row only when its *entire*
normalized Arabic narration is an exact contiguous word span of one target Ahmad/Darimi record
(or vice versa) and the shorter/longer token ratio is at least 88%. This is deliberately stricter
than ordinary cross-edition matching. The output is labelled parallel-narration wording, never
target-edition exact wording. Ambiguous target collisions are quarantined.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import shutil
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))

from acquire_ctan_hadith_en import (
    CTAN_EXPECTED_SHA256, CTAN_PACKAGE_PAGE, CTAN_PACKAGE_VERSION, TARGETS,
    fetch_ctan, load_core, parse_def, sha,
)
from hadeethenc_core_links import (
    _best_collection_match, _build_core_index, exact_word_span, match_identity, match_tokens,
)

OUT=ROOT/"source-vault"/"hadith"/"ctan-hadith"/"en-parallel-ahmad-darimi"
TARGET_CORE=("ahmad","darimi")
MIN_TOKENS=12
MIN_RATIO=0.88


def parse_ctan_rows(raw: bytes) -> dict[str,list[dict]]:
    zf=zipfile.ZipFile(io.BytesIO(raw))
    names=zf.namelist()
    if "hadith/README.md" not in names:
        raise ValueError("CTAN README missing")
    readme=zf.read("hadith/README.md").decode("utf-8")
    for phrase in (
        f"Version {CTAN_PACKAGE_VERSION}",
        "English translations",
        "Hadith text data",
        "Public domain",
        "source: The Unlicense",
    ):
        if phrase not in readme:
            raise ValueError(f"CTAN license/version evidence missing: {phrase}")

    result={}
    for collection in TARGETS:
        pattern=re.compile(
            rf"^hadith/tex/{re.escape(collection)}/hadithtext-{re.escape(collection)}-ch\d+\.def$"
        )
        files=sorted(name for name in names if pattern.match(name))
        if not files:
            raise ValueError(f"no CTAN chapter files for {collection}")
        rows=[]
        for name in files:
            rows.extend(parse_def(zf.read(name).decode("utf-8"),collection,name))
        result[collection]=rows
    return result


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,default=OUT)
    args=parser.parse_args()

    raw,resolved_url=fetch_ctan()
    if sha(raw)!=CTAN_EXPECTED_SHA256:
        raise ValueError("CTAN archive identity drift")
    source_rows=parse_ctan_rows(raw)

    target_core={collection:load_core(collection) for collection in TARGET_CORE}
    target_index={collection:_build_core_index(target_core[collection]) for collection in TARGET_CORE}

    proposals=defaultdict(list)
    stats={target:Counter() for target in TARGET_CORE}

    for source_collection,rows in source_rows.items():
        for row in rows:
            source_tokens=match_tokens(row["arabic"])
            if len(source_tokens)<MIN_TOKENS:
                continue
            for target in TARGET_CORE:
                stats[target]["source_rows_considered"]+=1
                match=_best_collection_match(row["arabic"],target_index[target])
                if match.get("status") not in {"exact","lexical"}:
                    stats[target]["no_strong_candidate"]+=1
                    continue
                number=str(match["number"])
                target_arabic=target_core[target][number]
                target_tokens=match_tokens(target_arabic)
                if len(target_tokens)<MIN_TOKENS:
                    stats[target]["target_too_short"]+=1
                    continue
                ratio=min(len(source_tokens),len(target_tokens))/max(len(source_tokens),len(target_tokens))
                if ratio<MIN_RATIO or not exact_word_span(row["arabic"],target_arabic):
                    stats[target]["not_near_full_exact_span"]+=1
                    continue

                source_identity=match_identity(row["arabic"])
                target_identity=match_identity(target_arabic)
                method="parallel_exact_identity" if source_identity==target_identity else "parallel_near_full_exact_span"
                item={
                    "target_collection":target,
                    "core_record_number":number,
                    "language":"en",
                    "text":row["text"],
                    "translation_kind":"parallel_narration_english",
                    "display_note":(
                        f"Parallel narration English wording from CTAN {source_collection}; "
                        f"verified against near-identical Arabic in {target} {number}."
                    ),
                    "source":"CTAN hadith package",
                    "source_collection":source_collection,
                    "source_record_number":row["source_number"],
                    "source_file":row["source_file"],
                    "source_package_version":CTAN_PACKAGE_VERSION,
                    "source_package_page":CTAN_PACKAGE_PAGE,
                    "source_archive_sha256":CTAN_EXPECTED_SHA256,
                    "verification":{
                        "match_method":method,
                        "token_length_ratio":ratio,
                        "source_tokens":len(source_tokens),
                        "target_tokens":len(target_tokens),
                        "source_arabic_sha256":sha(source_identity.encode("utf-8")),
                        "target_arabic_sha256":sha(target_identity.encode("utf-8")),
                        "translation_sha256":sha(row["text"].encode("utf-8")),
                    },
                }
                proposals[(target,number)].append(item)
                stats[target][method]+=1

    accepted=[]
    for (target,number),items in sorted(proposals.items(),key=lambda x:(x[0][0],int(x[0][1]))):
        # Same target with distinct published English wording is not auto-selected.
        by_text={item["verification"]["translation_sha256"]:item for item in items}
        if len(by_text)!=1:
            stats[target]["translation_collision_quarantined"]+=1
            continue
        item=next(iter(by_text.values()))
        # If identical English occurs in several source collections, keep deterministic provenance
        # from the lexicographically first source collection/record.
        same=[
            candidate for candidate in items
            if candidate["verification"]["translation_sha256"]==item["verification"]["translation_sha256"]
        ]
        same.sort(key=lambda x:(x["source_collection"],str(x["source_record_number"])))
        accepted.append(same[0])
        stats[target]["accepted_rows"]+=1

    out=args.output.resolve()
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    translations=out/"translations.jsonl"
    translations.write_text(
        "".join(json.dumps(row,ensure_ascii=False,separators=(",",":"))+"\n" for row in accepted),
        encoding="utf-8"
    )
    counts={target:int(stats[target]["accepted_rows"]) for target in TARGET_CORE}
    manifest={
        "schema":1,
        "provider":"CTAN hadith package",
        "package_version":CTAN_PACKAGE_VERSION,
        "captured_on":"2026-09-27",
        "runtime_network_required":False,
        "normal_build_network_required":False,
        "source_page":CTAN_PACKAGE_PAGE,
        "resolved_acquisition_url":resolved_url,
        "source_archive_sha256":CTAN_EXPECTED_SHA256,
        "license_declaration":"Hadith text data (.def files): Public domain (source: The Unlicense)",
        "target_collections":counts,
        "translation_record_count":len(accepted),
        "translations_sha256":hashlib.sha256(translations.read_bytes()).hexdigest(),
        "verification_policy":(
            "CTAN Arabic+English rows from seven published collections are reused for Ahmad/Darimi "
            "only as explicitly labelled parallel-narration wording. The entire normalized source "
            "or target Arabic must be one exact contiguous span of the other, both must have at "
            f"least {MIN_TOKENS} tokens, and shorter/longer token ratio must be >= {MIN_RATIO:.2f}. "
            "Distinct English collisions on one target record are quarantined. No number-only, "
            "semantic, AI or ordinary fuzzy mapping is accepted."
        ),
        "stats":{target:dict(sorted(stats[target].items())) for target in TARGET_CORE},
    }
    (out/"manifest.json").write_text(
        json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8"
    )
    (out/"README.md").write_text(
        "# CTAN parallel English candidates for Musnad Ahmad and Sunan ad-Darimi\n\n"
        "These are not claimed as target-edition translations. They are Public-Domain CTAN "
        "English wording for a narration whose Arabic is near-identical to a local Ahmad/Darimi "
        "record under the strict policy pinned in manifest.json. Normal builds remain offline.\n",
        encoding="utf-8"
    )
    print(json.dumps(manifest,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
