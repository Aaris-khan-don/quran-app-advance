#!/usr/bin/env python3
"""Recover seven-book English gaps from CTAN using exact Prophetic-matn parallels.

Maintainer-only acquisition. The existing direct CTAN mapping remains authoritative.
This tool considers ONLY local core records not already present in the checked-in direct
CTAN snapshot. A raw CTAN Arabic+English row may fill such a gap only when both source and
target expose a recognized Prophetic speech marker and their normalized tails satisfy:
- at least 12 tokens each;
- one complete tail is an exact contiguous word span of the other;
- shorter/longer tail ratio >= 0.75.
Different English candidates for one target are quarantined. Output is labelled parallel wording.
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
    CTAN_EXPECTED_SHA256, CTAN_PACKAGE_PAGE, CTAN_PACKAGE_VERSION,
    TARGETS, fetch_ctan, load_core, parse_def, sha,
)
from hadeethenc_core_links import match_identity, match_tokens

DIRECT=ROOT/"source-vault"/"hadith"/"ctan-hadith"/"en-core"
OUT=ROOT/"source-vault"/"hadith"/"ctan-hadith"/"en-sevenbook-gap-recovery"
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


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def marker_tail(arabic: str):
    tokens=match_tokens(arabic)
    best=-1
    marker=None
    for candidate in MARKERS:
        n=len(candidate)
        for i in range(len(tokens)-n+1):
            if tuple(tokens[i:i+n])==candidate and i>=best:
                best=i
                marker=candidate
    return (tokens[best:],marker) if best>=0 else ([],None)


def exact_span(left,right):
    if len(left)<MIN_TOKENS or len(right)<MIN_TOKENS:
        return False
    short,long=(left,right) if len(left)<=len(right) else (right,left)
    n=len(short)
    for i,token in enumerate(long):
        if token==short[0] and long[i:i+n]==short:
            return True
    return False


def direct_coverage():
    manifest=json.loads((DIRECT/"manifest.json").read_text(encoding="utf-8"))
    path=DIRECT/"translations.jsonl"
    if digest(path.read_bytes())!=manifest["translations_sha256"]:
        raise ValueError("Direct CTAN snapshot checksum mismatch")
    covered={cid:set() for cid in TARGETS}
    for raw in path.read_text(encoding="utf-8").splitlines():
        if not raw.strip():
            continue
        row=json.loads(raw)
        covered[row["collection"]].add(str(row["core_record_number"]))
    for cid in TARGETS:
        if len(covered[cid])!=int(manifest["collections"][cid]):
            raise ValueError(f"Direct CTAN coverage drift for {cid}")
    return manifest,covered


def parse_raw(raw: bytes):
    zf=zipfile.ZipFile(io.BytesIO(raw))
    names=zf.namelist()
    result={}
    for collection in TARGETS:
        pattern=re.compile(
            rf"^hadith/tex/{re.escape(collection)}/hadithtext-{re.escape(collection)}-ch\d+\.def$"
        )
        files=sorted(name for name in names if pattern.match(name))
        if not files:
            raise ValueError(f"No CTAN source files for {collection}")
        rows=[]
        for name in files:
            rows.extend(parse_def(zf.read(name).decode("utf-8"),collection,name))
        result[collection]=rows
    return result


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--output",type=Path,default=OUT)
    args=ap.parse_args()

    direct_manifest,covered=direct_coverage()
    raw,resolved_url=fetch_ctan()
    if sha(raw)!=CTAN_EXPECTED_SHA256:
        raise ValueError("CTAN archive identity drift")
    raw_rows=parse_raw(raw)

    core={cid:load_core(cid) for cid in TARGETS}
    missing={cid:set(core[cid])-covered[cid] for cid in TARGETS}

    tails={}
    markers={}
    indexes={}
    for cid in TARGETS:
        cid_tails={}
        cid_markers={}
        gram_index=defaultdict(list)
        for number in missing[cid]:
            tail,marker=marker_tail(core[cid][number])
            if len(tail)<MIN_TOKENS:
                continue
            cid_tails[number]=tail
            cid_markers[number]=marker
            for i in range(len(tail)-GRAM+1):
                gram_index[tuple(tail[i:i+GRAM])].append(number)
        tails[cid]=cid_tails
        markers[cid]=cid_markers
        indexes[cid]=gram_index

    proposals=defaultdict(list)
    stats={cid:Counter({
        "local_records":len(core[cid]),
        "direct_ctan_records":len(covered[cid]),
        "direct_ctan_missing_records":len(missing[cid]),
        "missing_records_with_long_prophetic_tail":len(tails[cid]),
    }) for cid in TARGETS}

    for source_collection in TARGETS:
        for row in raw_rows[source_collection]:
            source_tail,source_marker=marker_tail(row["arabic"])
            if len(source_tail)<MIN_TOKENS:
                continue
            for target in TARGETS:
                # Cross-collection parallels are allowed, but all output is explicitly labelled
                # parallel wording; the target itself must be a direct-CTAN gap.
                stats[target]["source_rows_considered"]+=1
                votes=Counter()
                for i in range(len(source_tail)-GRAM+1):
                    gram=tuple(source_tail[i:i+GRAM])
                    for number in indexes[target].get(gram,()):
                        votes[number]+=1
                shortlist=[n for n,hits in votes.most_common(80) if hits>=2]
                if not shortlist:
                    continue
                source_identity=" ".join(source_tail)
                for number in shortlist:
                    target_tail=tails[target][number]
                    ratio=min(len(source_tail),len(target_tail))/max(len(source_tail),len(target_tail))
                    if ratio<MIN_RATIO or not exact_span(source_tail,target_tail):
                        continue
                    target_identity=" ".join(target_tail)
                    method=(
                        "prophetic_tail_exact_identity"
                        if source_identity==target_identity
                        else "prophetic_tail_exact_span"
                    )
                    proposals[(target,number)].append({
                        "target_collection":target,
                        "core_record_number":number,
                        "language":"en",
                        "text":row["text"],
                        "translation_kind":"parallel_narration_english",
                        "source":"CTAN hadith package",
                        "source_collection":source_collection,
                        "source_record_number":row["source_number"],
                        "source_file":row["source_file"],
                        "display_note":(
                            f"Parallel CTAN {source_collection} English wording; Prophetic Arabic "
                            f"matn tail exact/near-exact for local {target} {number}."
                        ),
                        "verification":{
                            "match_method":method,
                            "source_marker":" ".join(source_marker or ()),
                            "target_marker":" ".join(markers[target][number] or ()),
                            "tail_length_ratio":ratio,
                            "source_tail_tokens":len(source_tail),
                            "target_tail_tokens":len(target_tail),
                            "candidate_gram_hits":votes[number],
                            "source_tail_sha256":digest(source_identity.encode("utf-8")),
                            "target_tail_sha256":digest(target_identity.encode("utf-8")),
                            "target_arabic_sha256":digest(
                                match_identity(core[target][number]).encode("utf-8")
                            ),
                            "translation_sha256":digest(row["text"].encode("utf-8")),
                        },
                    })
                    stats[target][method]+=1

    accepted=[]
    for (target,number),items in sorted(
        proposals.items(),key=lambda x:(x[0][0],int(x[0][1]))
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
    counts={cid:int(stats[cid]["accepted_rows"]) for cid in TARGETS}
    manifest={
        "schema":1,
        "provider":"CTAN hadith package",
        "package_version":CTAN_PACKAGE_VERSION,
        "captured_on":"2026-09-27",
        "runtime_network_required":False,
        "normal_build_network_required":False,
        "source_page":CTAN_PACKAGE_PAGE,
        "source_archive_sha256":CTAN_EXPECTED_SHA256,
        "direct_snapshot_translations_sha256":direct_manifest["translations_sha256"],
        "license_declaration":direct_manifest["license_declaration"],
        "target_collections":counts,
        "translation_record_count":len(accepted),
        "translations_sha256":digest(path.read_bytes()),
        "verification_policy":(
            "Only local records absent from the direct CTAN snapshot are eligible. Source and "
            "target must both expose a recognized Prophetic marker; tails have >=12 tokens; one "
            "whole normalized tail is an exact contiguous span of the other; tail length ratio "
            ">=0.75. Distinct English collisions are quarantined. Output is parallel-narration "
            "wording, not target-edition exact translation. No number-only, semantic, AI or fuzzy mapping."
        ),
        "stats":{cid:dict(sorted(stats[cid].items())) for cid in TARGETS},
    }
    (out/"manifest.json").write_text(
        json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8"
    )
    (out/"README.md").write_text(
        "# CTAN seven-book English gap recovery\n\n"
        "Public-Domain CTAN English parallel wording for local records not covered by the direct "
        "CTAN identity mapping. Every row passes the exact Prophetic-matn-tail policy in the manifest.\n",
        encoding="utf-8",
    )
    print(json.dumps(manifest,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
