#!/usr/bin/env python3
"""Build strict Prophetic-matn parallel English candidates for Ahmad and Darimi.

Network-free maintainer tool. It consumes the already SHA-256 locked CTAN seven-book snapshot
checked into source-vault plus the pinned local Open-Hadith-Data Arabic corpus.

This is NOT a claim that CTAN translated the Ahmad/Darimi edition. A row is emitted only when:
- source and target both contain a recognized Prophetic speech marker;
- the normalized tail starting at the LAST such marker has at least 12 Arabic tokens on each side;
- one complete normalized tail is an exact contiguous word span of the other;
- shorter/longer tail length ratio is >= 0.75;
- competing CTAN source rows with different English wording for one target are quarantined.

Output wording is explicitly labelled parallel_narration_english.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))

from prepare_open_hadith_data import plain_records, source_paths
from hadeethenc_core_links import match_identity, match_tokens

CORE=ROOT/"source-vault"/"hadith"/"open-hadith-data"
CTAN=ROOT/"source-vault"/"hadith"/"ctan-hadith"/"en-core"
OUT=ROOT/"source-vault"/"hadith"/"ctan-hadith"/"en-parallel-prophetic-matn"
TARGETS=("ahmad","darimi")
MIN_TOKENS=12
MIN_RATIO=0.75
GRAM=6

MARKERS=(
    ("قال","رسول","الله"),
    ("سمعت","رسول","الله"),
    ("عن","رسول","الله"),
    ("ان","رسول","الله"),
    ("قال","النبي"),
    ("سمعت","النبي"),
    ("عن","النبي"),
    ("ان","النبي"),
)


def sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_core(collection: str) -> dict[str,str]:
    inventory=json.loads((CORE/"SOURCE.json").read_text(encoding="utf-8"))
    meta=inventory["collections"][collection]
    return plain_records(source_paths(CORE,str(meta["local"])))


def marker_tail(arabic: str) -> tuple[list[str],tuple[str,...] | None]:
    tokens=match_tokens(arabic)
    best_pos=-1
    best_marker=None
    for marker in MARKERS:
        n=len(marker)
        for i in range(0,len(tokens)-n+1):
            if tuple(tokens[i:i+n])==marker and i>=best_pos:
                best_pos=i
                best_marker=marker
    if best_pos<0:
        return [],None
    tail=tokens[best_pos:]
    return tail,best_marker


def exact_span_tokens(left: list[str],right: list[str]) -> bool:
    if not left or not right:
        return False
    short,long=(left,right) if len(left)<=len(right) else (right,left)
    n=len(short)
    if n<MIN_TOKENS:
        return False
    first=short[0]
    for i,token in enumerate(long):
        if token==first and long[i:i+n]==short:
            return True
    return False


def load_ctan_snapshot() -> tuple[dict, list[dict]]:
    manifest=json.loads((CTAN/"manifest.json").read_text(encoding="utf-8"))
    path=CTAN/"translations.jsonl"
    if manifest.get("provider")!="CTAN hadith package":
        raise ValueError("Unexpected CTAN provider")
    if manifest.get("runtime_network_required") is not False:
        raise ValueError("CTAN snapshot must be offline")
    if sha_bytes(path.read_bytes())!=manifest.get("translations_sha256"):
        raise ValueError("CTAN translation snapshot checksum mismatch")
    records=[]
    for line_no,raw in enumerate(path.read_text(encoding="utf-8").splitlines(),1):
        if not raw.strip():
            continue
        row=json.loads(raw)
        if row.get("language")!="en" or not row.get("text"):
            raise ValueError(f"Bad CTAN row {line_no}")
        records.append(row)
    if len(records)!=int(manifest.get("translation_record_count") or 0):
        raise ValueError("CTAN row count mismatch")
    return manifest,records


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--output",type=Path,default=OUT)
    args=ap.parse_args()

    ctan_manifest,ctan_rows=load_ctan_snapshot()
    source_collections=sorted(ctan_manifest["collections"])
    source_core={cid:load_core(cid) for cid in source_collections}
    target_core={cid:load_core(cid) for cid in TARGETS}

    # Build target Prophetic-tail inverted indexes.
    target_tail={}
    target_marker={}
    target_grams={}
    for target in TARGETS:
        tails={}
        markers={}
        grams=defaultdict(list)
        for number,arabic in target_core[target].items():
            tail,marker=marker_tail(arabic)
            if len(tail)<MIN_TOKENS:
                continue
            tails[number]=tail
            markers[number]=marker
            for i in range(len(tail)-GRAM+1):
                grams[tuple(tail[i:i+GRAM])].append(number)
        target_tail[target]=tails
        target_marker[target]=markers
        target_grams[target]=grams

    proposals=defaultdict(list)
    stats={target:Counter() for target in TARGETS}

    for row in ctan_rows:
        source_collection=row["collection"]
        source_number=str(row["core_record_number"])
        source_arabic=source_core[source_collection].get(source_number)
        if not source_arabic:
            raise ValueError(f"CTAN row lost local source Arabic {source_collection}:{source_number}")
        source_tail,source_marker=marker_tail(source_arabic)
        if len(source_tail)<MIN_TOKENS:
            for target in TARGETS:
                stats[target]["source_without_long_prophetic_tail"]+=1
            continue

        for target in TARGETS:
            stats[target]["source_rows_considered"]+=1
            votes=Counter()
            for i in range(len(source_tail)-GRAM+1):
                gram=tuple(source_tail[i:i+GRAM])
                for number in target_grams[target].get(gram,()):
                    votes[number]+=1
            shortlist=[num for num,hits in votes.most_common(80) if hits>=2]
            if not shortlist:
                stats[target]["no_tail_candidate"]+=1
                continue

            matched_here=0
            for number in shortlist:
                target_tail_tokens=target_tail[target][number]
                ratio=min(len(source_tail),len(target_tail_tokens))/max(
                    len(source_tail),len(target_tail_tokens)
                )
                if ratio<MIN_RATIO:
                    continue
                if not exact_span_tokens(source_tail,target_tail_tokens):
                    continue

                source_tail_identity=" ".join(source_tail)
                target_tail_identity=" ".join(target_tail_tokens)
                method=(
                    "prophetic_tail_exact_identity"
                    if source_tail_identity==target_tail_identity
                    else "prophetic_tail_exact_span"
                )
                item={
                    "target_collection":target,
                    "core_record_number":number,
                    "language":"en",
                    "text":row["text"],
                    "translation_kind":"parallel_narration_english",
                    "display_note":(
                        f"Parallel narration English wording from CTAN {source_collection}; "
                        f"the Prophetic Arabic matn tail is exact/near-exact in {target} {number}."
                    ),
                    "source":"CTAN hadith package",
                    "source_collection":source_collection,
                    "source_record_number":row["source_record_number"],
                    "source_core_record_number":source_number,
                    "source_package_version":ctan_manifest["package_version"],
                    "source_package_page":ctan_manifest["source_page"],
                    "source_archive_sha256":ctan_manifest["source_archive_sha256"],
                    "verification":{
                        "match_method":method,
                        "source_marker":" ".join(source_marker or ()),
                        "target_marker":" ".join(target_marker[target][number] or ()),
                        "tail_length_ratio":ratio,
                        "source_tail_tokens":len(source_tail),
                        "target_tail_tokens":len(target_tail_tokens),
                        "candidate_gram_hits":votes[number],
                        "source_tail_sha256":sha_bytes(source_tail_identity.encode("utf-8")),
                        "target_tail_sha256":sha_bytes(target_tail_identity.encode("utf-8")),
                        "target_arabic_sha256":sha_bytes(
                            match_identity(target_core[target][number]).encode("utf-8")
                        ),
                        "translation_sha256":sha_bytes(row["text"].encode("utf-8")),
                    },
                }
                proposals[(target,number)].append(item)
                stats[target][method]+=1
                matched_here+=1
            if not matched_here:
                stats[target]["candidate_failed_exact_tail_gate"]+=1

    accepted=[]
    for (target,number),items in sorted(
        proposals.items(),key=lambda item:(item[0][0],int(item[0][1]))
    ):
        by_text=defaultdict(list)
        for item in items:
            by_text[item["verification"]["translation_sha256"]].append(item)
        if len(by_text)!=1:
            stats[target]["translation_collision_quarantined"]+=1
            continue
        same=next(iter(by_text.values()))
        same.sort(key=lambda x:(x["source_collection"],str(x["source_record_number"])))
        accepted.append(same[0])
        stats[target]["accepted_rows"]+=1

    out=args.output.resolve()
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    path=out/"translations.jsonl"
    path.write_text(
        "".join(json.dumps(row,ensure_ascii=False,separators=(",",":"))+"\n" for row in accepted),
        encoding="utf-8",
    )
    counts={target:int(stats[target]["accepted_rows"]) for target in TARGETS}
    manifest={
        "schema":1,
        "provider":"CTAN hadith package",
        "package_version":ctan_manifest["package_version"],
        "captured_on":"2026-09-27",
        "runtime_network_required":False,
        "normal_build_network_required":False,
        "source_snapshot_translations_sha256":ctan_manifest["translations_sha256"],
        "source_archive_sha256":ctan_manifest["source_archive_sha256"],
        "source_page":ctan_manifest["source_page"],
        "license_declaration":ctan_manifest["license_declaration"],
        "target_collections":counts,
        "translation_record_count":len(accepted),
        "translations_sha256":sha_bytes(path.read_bytes()),
        "verification_policy":(
            "Source and target must both expose a recognized Prophetic-speech marker. "
            "The normalized tail from the last marker must have >=12 tokens on both sides, "
            "one entire tail must be an exact contiguous word span of the other, and "
            "shorter/longer tail ratio must be >=0.75. Distinct English collisions on one "
            "target are quarantined. Output is labelled parallel-narration wording, not "
            "target-edition exact translation. No number-only, semantic, AI or fuzzy mapping."
        ),
        "stats":{target:dict(sorted(stats[target].items())) for target in TARGETS},
    }
    (out/"manifest.json").write_text(
        json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8"
    )
    (out/"README.md").write_text(
        "# CTAN Prophetic-matn parallel English for Ahmad and Darimi\n\n"
        "These rows are assistive parallel-narration wording, not claimed as exact target-edition "
        "translations. Source and target Prophetic Arabic tails pass the exact-contiguous policy "
        "pinned in manifest.json. Normal app/build operation is offline.\n",
        encoding="utf-8",
    )
    print(json.dumps(manifest,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
