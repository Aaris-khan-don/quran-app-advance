#!/usr/bin/env python3
"""Acquire CTAN Hadith package English for all seven available canonical collections.

Maintainer-only network acquisition. Normal Android/content builds never call this tool.

CTAN package hadith v1.1.0 publishes its generated .def Hadith data as Public Domain
(source noted by the package as The Unlicense) and contains Arabic and English in the same row.
A translation is frozen only when the row's Arabic maps strongly and uniquely to the pinned
local Open-Hadith-Data core record. Number-only joins, semantic/AI matching, weak split/merge
matches, and ambiguous collisions are rejected.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import shutil
import sys
import urllib.request
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))

from prepare_open_hadith_data import plain_records, source_paths
from hadeethenc_core_links import _best_collection_match, _build_core_index, match_identity, match_tokens

CTAN_URL="https://mirrors.ctan.org/macros/unicodetex/latex/hadith.zip"
CTAN_URLS=(
    CTAN_URL,
    "https://ctan.math.illinois.edu/macros/unicodetex/latex/hadith.zip",
    "https://ctan.math.washington.edu/tex-archive/macros/unicodetex/latex/hadith.zip",
    "https://mirror.math.princeton.edu/pub/CTAN/macros/unicodetex/latex/hadith.zip",
)
CTAN_EXPECTED_SHA256="3e8588b67dcf1766b6648042e2625df83807ef4ac8f418e06bbdf050f065cd1d"
CTAN_PACKAGE_VERSION="1.1.0"
CTAN_PACKAGE_PAGE="https://ctan.org/pkg/hadith"
CORE=ROOT/"source-vault"/"hadith"/"open-hadith-data"
OUT=ROOT/"source-vault"/"hadith"/"ctan-hadith"/"en-core"
TARGETS=("bukhari","muslim","abudawud","tirmidhi","nasai","ibnmajah","malik")


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fetch_ctan() -> tuple[bytes,str]:
    errors=[]
    for url in CTAN_URLS:
        try:
            req=urllib.request.Request(
                url,headers={"User-Agent":"Aaris-Quran-SourceVault/1.0"}
            )
            with urllib.request.urlopen(req,timeout=120) as response:
                data=response.read()
            if not data:
                errors.append(f"{url}: empty response")
                continue
            digest=sha(data)
            if digest != CTAN_EXPECTED_SHA256:
                errors.append(f"{url}: unexpected sha256 {digest}")
                continue
            return data,url
        except Exception as exc:
            errors.append(f"{url}: {type(exc).__name__}: {exc}")
    raise ValueError("No verified CTAN mirror succeeded: " + " | ".join(errors))


def parse_braced(text: str, pos: int) -> tuple[str,int]:
    while pos < len(text) and text[pos].isspace():
        pos += 1
    if pos >= len(text) or text[pos] != "{":
        raise ValueError(f"expected opening brace at offset {pos}")
    pos += 1
    depth=1
    out=[]
    while pos < len(text):
        ch=text[pos]
        if ch=="\\" and pos+1 < len(text):
            out.append(ch)
            pos += 1
            out.append(text[pos])
        elif ch=="{":
            depth += 1
            out.append(ch)
        elif ch=="}":
            depth -= 1
            if depth == 0:
                return "".join(out),pos+1
            out.append(ch)
        else:
            out.append(ch)
        pos += 1
    raise ValueError("unterminated braced argument")


def parse_macro_arg(body: str, macro: str) -> str:
    marker="\\"+macro
    start=body.find(marker)
    if start < 0:
        raise ValueError(f"missing {marker}")
    value,_=parse_braced(body,start+len(marker))
    return value


def clean_translation(value: str) -> str:
    # CTAN escapes a literal tilde with this standard TeX command in a few English rows.
    # Normalize only this known display escape; unknown control sequences still fail closed.
    value=value.replace("\\textasciitilde{}","~").replace("\\textasciitilde","~")
    value=value.replace("\\%","%").replace("\\&","&").replace("\\#","#")
    value=value.replace("\\_","_").replace("\\{","{").replace("\\}","}")
    value=re.sub(r"[ \t\r\f\v]+"," ",value)
    value=re.sub(r" *\n *"," ",value)
    value=re.sub(r"\s+"," ",value).strip()
    if re.search(r"\\[A-Za-z@]+",value):
        raise ValueError("unexpected TeX control sequence in translation")
    return value


def parse_def(text: str, expected_collection: str, source_file: str) -> list[dict]:
    marker="\\hadithdefcmd"
    pos=0
    rows=[]
    while True:
        start=text.find(marker,pos)
        if start < 0:
            break
        pos=start+len(marker)
        collection,pos=parse_braced(text,pos)
        number,pos=parse_braced(text,pos)
        body,pos=parse_braced(text,pos)
        collection=collection.strip()
        number=number.strip()
        if collection != expected_collection:
            raise ValueError(f"{source_file}: unexpected collection {collection}")
        if not re.fullmatch(r"\d+(?:(?:[A-Za-z]\d*)|(?:\.\d+))?",number):
            raise ValueError(f"{source_file}: invalid source provenance id {number!r}")
        no_marker=body.find("\\hadithno")
        if no_marker < 0:
            raise ValueError(f"{source_file}: row {number} has no hadithno")
        arabic=body[:no_marker].strip()
        raw_trans=parse_macro_arg(body,"hadithtrans")
        try:
            trans=clean_translation(raw_trans)
        except ValueError as exc:
            controls=sorted(set(re.findall(r"\\[A-Za-z@]+",raw_trans)))
            first=re.search(r"\\[A-Za-z@]+",raw_trans)
            around=(
                raw_trans[max(0,first.start()-120):min(len(raw_trans),first.end()+180)]
                if first else raw_trans[:360]
            )
            raise ValueError(
                f"{source_file}: row {number}: {exc}; controls={controls}; "
                f"context={around!r}"
            ) from exc
        grade=(
            parse_macro_arg(body,"hadithgrade").strip()
            if "\\hadithgrade" in body else ""
        )
        printed=parse_macro_arg(body,"hadithno").strip()
        canonical_source_number=re.sub(r"p(?=\d+$)",".",number,flags=re.I)
        if printed != canonical_source_number:
            raise ValueError(
                f"{source_file}: id/hadithno mismatch {number} -> "
                f"{canonical_source_number} != {printed}"
            )
        if not arabic or not trans:
            # Some generated source ids are placeholders. Without both source Arabic and
            # published English there is no safe identity-preserving row to import.
            continue
        rows.append({
            "source_number":number,
            "arabic":arabic,
            "text":trans,
            "grade":grade,
            "source_file":source_file,
        })
    return rows


def load_core(collection: str) -> dict[str,str]:
    inventory=json.loads((CORE/"SOURCE.json").read_text(encoding="utf-8"))
    meta=inventory["collections"][collection]
    return plain_records(source_paths(CORE,str(meta["local"])))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,default=OUT)
    args=parser.parse_args()

    raw,resolved_url=fetch_ctan()
    actual_sha=sha(raw)

    zf=zipfile.ZipFile(io.BytesIO(raw))
    names=zf.namelist()
    if "hadith/README.md" not in names:
        raise ValueError("CTAN README missing")
    readme=zf.read("hadith/README.md").decode("utf-8")
    required_phrases=[
        f"Version {CTAN_PACKAGE_VERSION}",
        "English translations",
        "Hadith text data",
        "Public domain",
        "source: The Unlicense",
    ]
    for phrase in required_phrases:
        if phrase not in readme:
            raise ValueError(f"CTAN license/version evidence missing: {phrase}")

    source_rows={}
    stats={}
    for collection in TARGETS:
        pattern=re.compile(
            rf"^hadith/tex/{re.escape(collection)}/hadithtext-{re.escape(collection)}-ch\d+\.def$"
        )
        files=sorted(n for n in names if pattern.match(n))
        if not files:
            raise ValueError(f"no CTAN chapter files for {collection}")
        rows=[]
        for name in files:
            text=zf.read(name).decode("utf-8")
            rows.extend(parse_def(text,collection,name))
        seen=set()
        for row in rows:
            key=row["source_number"]
            if key in seen:
                raise ValueError(f"{collection}: duplicate source id {key}")
            seen.add(key)
        source_rows[collection]=rows
        stats[collection]=Counter({
            "ctan_chapter_files":len(files),
            "ctan_rows":len(rows),
        })

    expected_min={"bukhari":7000,"muslim":7000,"abudawud":5000,"tirmidhi":3700,"nasai":5200,"ibnmajah":4000,"malik":1600}
    for collection,minimum in expected_min.items():
        if len(source_rows[collection]) < minimum:
            raise ValueError(
                f"{collection}: suspiciously low CTAN parse {len(source_rows[collection])}"
            )

    accepted=[]
    collection_counts={}
    for collection in TARGETS:
        core=load_core(collection)
        index=_build_core_index(core)
        proposals=defaultdict(list)
        for row in source_rows[collection]:
            stats[collection]["rows_considered"]+=1
            match=_best_collection_match(row["arabic"],index)
            if match.get("status") not in {"exact","lexical"}:
                stats[collection]["arabic_unmatched"]+=1
                continue
            number=str(match["number"])
            source_tokens=match_tokens(row["arabic"])
            core_tokens=match_tokens(core[number])
            ratio=min(len(source_tokens),len(core_tokens))/max(
                1,max(len(source_tokens),len(core_tokens))
            )
            if len(source_tokens)<8 or ratio<0.72:
                stats[collection]["split_or_length_rejected"]+=1
                continue
            proposals[number].append({
                "collection":collection,
                "core_record_number":number,
                "language":"en",
                "text":row["text"],
                "grade":row["grade"],
                "source":"CTAN hadith package",
                "source_package_version":CTAN_PACKAGE_VERSION,
                "source_package_page":CTAN_PACKAGE_PAGE,
                "source_archive_sha256":actual_sha,
                "source_record_number":row["source_number"],
                "source_file":row["source_file"],
                "verification":{
                    "arabic_match_method":match["status"],
                    "arabic_match_metrics":match.get("best"),
                    "arabic_length_ratio":ratio,
                    "source_arabic_sha256":sha(match_identity(row["arabic"]).encode("utf-8")),
                    "core_arabic_sha256":sha(match_identity(core[number]).encode("utf-8")),
                    "translation_sha256":sha(row["text"].encode("utf-8")),
                },
            })
            stats[collection]["arabic_matched"]+=1

        rows=[]
        for number,items in sorted(proposals.items(),key=lambda item:int(item[0])):
            unique={item["verification"]["translation_sha256"]:item for item in items}
            if len(unique)!=1:
                stats[collection]["core_collision_quarantined"]+=1
                continue
            rows.append(next(iter(unique.values())))
        stats[collection]["accepted_rows"]=len(rows)
        collection_counts[collection]=len(rows)
        accepted.extend(rows)

    accepted_min={
        "bukhari":4000,
        "muslim":3000,
        "abudawud":2500,
        "tirmidhi":2500,
        "nasai":3500,
        "ibnmajah":3000,
        "malik":900,
    }
    low={k:collection_counts.get(k,0) for k,v in accepted_min.items() if collection_counts.get(k,0)<v}
    if low:
        raise ValueError(f"suspiciously low verified CTAN coverage: {low}; all={collection_counts}")

    out=args.output.resolve()
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    translations=out/"translations.jsonl"
    translations.write_text(
        "".join(json.dumps(row,ensure_ascii=False,separators=(",",":"))+"\n" for row in accepted),
        encoding="utf-8"
    )

    manifest={
        "schema":1,
        "provider":"CTAN hadith package",
        "package":"hadith",
        "package_version":CTAN_PACKAGE_VERSION,
        "captured_on":"2026-09-27",
        "runtime_network_required":False,
        "normal_build_network_required":False,
        "source_url":CTAN_URL,
        "resolved_acquisition_url":resolved_url,
        "source_page":CTAN_PACKAGE_PAGE,
        "source_archive_sha256":actual_sha,
        "license_declaration":"Hadith text data (.def files): Public domain (source: The Unlicense)",
        "upstream_data_source":"fawazahmed0/hadith-api, as declared by CTAN package README",
        "collections":collection_counts,
        "translation_record_count":len(accepted),
        "translations_sha256":sha(translations.read_bytes()),
        "verification_policy":(
            "Arabic and English are read from the same CTAN hadithdefcmd row. The CTAN Arabic "
            "must map uniquely to the pinned local collection by deterministic Arabic identity, "
            "with source/core token-length ratio >=72%. Number-only, semantic, AI, split/merge "
            "and ambiguous collision mappings are rejected. Existing higher-priority translations "
            "are not overwritten at build time."
        ),
        "stats":{cid:dict(sorted(stats[cid].items())) for cid in TARGETS},
    }
    (out/"manifest.json").write_text(
        json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8"
    )
    (out/"README.md").write_text(
        "# CTAN Hadith English local snapshot\n\n"
        f"Source: {CTAN_PACKAGE_PAGE}\n\n"
        f"Version: {CTAN_PACKAGE_VERSION}\n\n"
        f"Archive SHA-256: {actual_sha}\n\n"
        "The CTAN package README declares the generated Hadith text data (.def files) Public "
        "Domain (source: The Unlicense). This normalized snapshot contains only rows from the seven "
        "available CTAN collections that independently map to the pinned local Arabic core. "
        "Normal builds never contact CTAN.\n",
        encoding="utf-8"
    )
    (out/"LICENSE-EVIDENCE.md").write_text(
        "# CTAN source declaration\n\n"
        "Package: hadith 1.1.0\n\n"
        "The source package README states that package code/documentation is LPPL 1.3c and "
        "Hadith text data in the generated .def files is Public Domain, citing The Unlicense "
        "as its data source. The exact downloaded archive is pinned by SHA-256 in manifest.json.\n",
        encoding="utf-8"
    )
    print(json.dumps(manifest,ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
