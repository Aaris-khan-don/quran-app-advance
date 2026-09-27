#!/usr/bin/env python3
"""Acquire IslamHouse Bright Pearls English for Abu Dawud/Tirmidhi by text identity.

Maintainer-only network acquisition. Final displayed wording comes only from IslamHouse.
Pinned Arabic/English edition files are used transiently as identity witnesses; their English
wording is never copied into the output. Normal Android/content builds must never run this tool.

Unlike an edition-number join, this importer does not trust Bright Pearls' printed reference
numbers because they can belong to a different numbering convention. A row survives only when:
1) the complete Bright Pearls English narration has a strong, unique lexical identity match
   against one bridge English narration inside the target collection;
2) the paired bridge Arabic narration maps strongly and uniquely to the pinned local Arabic core;
3) source/core Arabic lengths are compatible;
4) collisions are quarantined.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
import unicodedata
import urllib.request
import zipfile
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from prepare_open_hadith_data import plain_records, source_paths
from hadeethenc_core_links import _best_collection_match, _build_core_index, match_identity, match_tokens

PAGE="https://islamhouse.com/en/books/2830581/"
DOCX_URL="https://d1.islamhouse.com/data/en/ih_books/single2/en-the-bright-pearls.docx"
POLICY_REPO="https://github.com/IslamHouse-API/multilingual-quran-hadith-islamic-content-database-api-hub"
POLICY_COMMIT="2d8afef6ad3b994f2e21f06671497157b0b8cf1e"
BRIDGE_REPO="https://github.com/fawazahmed0/hadith-api"
BRIDGE_COMMIT="df57907be35291c91ad6a6691180e22ca9920784"
CORE=ROOT/"source-vault"/"hadith"/"open-hadith-data"
OUT=ROOT/"source-vault"/"hadith"/"islamhouse"/"bright-pearls-en"

TARGETS={
    "abudawud":{
        "eng":"database/linebyline/eng-abudawud.txt",
        "ara":"database/linebyline/ara-abudawud.txt",
        "label":"Sunan Abu Dawud",
    },
    "tirmidhi":{
        "eng":"database/linebyline/eng-tirmidhi.txt",
        "ara":"database/linebyline/ara-tirmidhi.txt",
        "label":"Jami At-Tirmidhi",
    },
}
NS="{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"

def sha(data): return hashlib.sha256(data).hexdigest()

def fetch(url):
    req=urllib.request.Request(url,headers={"User-Agent":"Aaris-Quran-SourceVault/1.0"})
    with urllib.request.urlopen(req,timeout=120) as r: data=r.read()
    if not data: raise ValueError("empty source: "+url)
    return data

def raw_url(path):
    return f"https://raw.githubusercontent.com/fawazahmed0/hadith-api/{BRIDGE_COMMIT}/{path}"

def parse_lines(data, expected_name, expected_book):
    """Parse integer hadith rows and validate/ignore the JSON metadata trailer.

    Supplemental decimal ids (for example 815.2) are excluded because they cannot be represented
    as stable local core ids. Any other malformed pre-trailer line is a hard failure.
    """
    lines=data.decode("utf-8-sig").splitlines()
    out={}
    metadata_start=None
    decimal_rows=0
    for no,raw in enumerate(lines,1):
        s=raw.strip()
        if not s: continue
        if s.startswith("{"):
            metadata_start=no-1
            break
        if re.match(r"^\d+\.\d+\s*\|",s):
            decimal_rows+=1
            continue
        m=re.match(r"^(\d+)\s*\|\s*(.*)$",s,re.S)
        if not m:
            raise ValueError(f"bad bridge line {no}: {s[:90]!r}")
        key=int(m.group(1)); text=m.group(2).strip()
        if key in out or not text:
            raise ValueError(f"duplicate/empty bridge row {key}")
        out[key]=text
    metadata={}
    if metadata_start is not None:
        trailer="\n".join(lines[metadata_start:]).strip()
        metadata=json.loads(trailer)
        if metadata.get("name") != expected_name or metadata.get("book") != expected_book:
            raise ValueError(
                f"unexpected bridge metadata {metadata.get('name')}/{metadata.get('book')}"
            )
    return out,metadata,decimal_rows

def paragraphs(data):
    with zipfile.ZipFile(BytesIO(data)) as z:
        root=ET.fromstring(z.read("word/document.xml"))
    out=[]
    for p in root.iter(NS+"p"):
        text="".join(t.text or "" for t in p.iter(NS+"t"))
        text=re.sub(r"\s+"," ",text).strip()
        if text: out.append(text)
    return out

def fold(value):
    value=unicodedata.normalize("NFKD",str(value or ""))
    value="".join(ch for ch in value if not unicodedata.combining(ch))
    return value.replace("‘","'").replace("’","'").replace("“",'"').replace("”",'"')

def english_tokens(value):
    value=fold(value).lower()
    value=re.sub(r"<[^>]+>"," ",value)
    value=re.sub(r"\b(?:peace and blessings of allah be upon him|peace be upon him|pbuh|saws|saw)\b"," ",value)
    value=re.sub(r"[^a-z0-9']+"," ",value)
    return [x.strip("'") for x in value.split() if x.strip("'")]

def grams(tokens,n=5):
    if len(tokens)<n: return set()
    return {tuple(tokens[i:i+n]) for i in range(len(tokens)-n+1)}

def looks_like_reference(value):
    t=fold(value)
    return bool(re.search(
        r"(?:Sahih\s+(?:Al-)?Bukhari|Sahih\s+Muslim|Sunan\s+Abu\s+Daw|"
        r"Jami.?\s+(?:At-)?Tirmidh|Sunan\s+An-Nasa|Sunan\s+Ibn\s+Majah).*?"
        r"Hadith\s+no\.?",
        t,re.I
    ))

def bright_records(data):
    """Extract narration paragraphs immediately followed by Six-Books reference blocks."""
    ps=paragraphs(data)
    rows=[]
    seen=set()
    for i,p in enumerate(ps):
        if not looks_like_reference(p) or i==0:
            continue
        text=ps[i-1].strip()
        toks=english_tokens(text)
        if (
            len(toks)<8
            or looks_like_reference(text)
            or text.lower().startswith("chapter:")
            or text.lower().startswith("book ")
        ):
            continue
        key=sha(" ".join(toks).encode("utf-8"))
        if key in seen: continue
        seen.add(key)
        rows.append({"text":text,"reference_block":p,"paragraph_index":i})
    return rows,ps

def identity_metrics(source,candidate):
    x,y=english_tokens(source),english_tokens(candidate)
    if len(x)<8 or len(y)<8:
        return {"score":0.0,"source_coverage":0.0,"candidate_coverage":0.0,"sequence_ratio":0.0}
    gx,gy=grams(x),grams(y)
    shared=len(gx&gy)
    sc=shared/max(1,len(gx)); cc=shared/max(1,len(gy))
    seq=SequenceMatcher(None,x,y,autojunk=False).ratio()
    return {
        "score":min(sc,cc)*0.78+seq*0.22,
        "source_coverage":sc,
        "candidate_coverage":cc,
        "sequence_ratio":seq,
        "shared_5grams":shared,
        "source_tokens":len(x),
        "candidate_tokens":len(y),
    }

def make_english_index(rows):
    index=defaultdict(list)
    tokens={}
    for key,text in rows.items():
        toks=english_tokens(text)
        tokens[key]=toks
        for g in grams(toks):
            index[g].append(key)
    return index,tokens

def best_english(source,rows,index):
    toks=english_tokens(source)
    gs=list(grams(toks))
    if len(toks)<8 or not gs:
        return None,{"status":"too_short"}
    votes=Counter()
    useful=sorted((g for g in gs if g in index),key=lambda g:(len(index[g]),g))[:100]
    for g in useful:
        for key in index[g]: votes[key]+=1
    if not votes:
        return None,{"status":"no_candidate"}

    ranked=[]
    for key,_ in votes.most_common(25):
        m=identity_metrics(source,rows[key])
        ranked.append((m["score"],key,m))
    ranked.sort(key=lambda x:(-x[0],x[1]))
    score,key,m=ranked[0]
    second=ranked[1][0] if len(ranked)>1 else 0.0
    m=dict(m); m["margin"]=score-second; m["anchor_votes"]=votes[key]

    # Strong bidirectional text identity. The >=94% escape permits near-identical repeated wording
    # even when another bridge row is also very similar; otherwise require a clear best-match gap.
    ok=(
        m["shared_5grams"]>=4
        and m["source_coverage"]>=0.68
        and m["candidate_coverage"]>=0.68
        and m["sequence_ratio"]>=0.70
        and (m["margin"]>=0.05 or min(m["source_coverage"],m["candidate_coverage"])>=0.94)
    )
    m["status"]="matched" if ok else "weak_or_ambiguous"
    m["bridge_id"]=key
    return (key,m) if ok else (None,m)

def load_core(collection):
    inv=json.loads((CORE/"SOURCE.json").read_text(encoding="utf-8"))
    return plain_records(source_paths(CORE,str(inv["collections"][collection]["local"])))

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--output",type=Path,default=OUT)
    a=ap.parse_args()

    docx=fetch(DOCX_URL)
    source_rows,all_paragraphs=bright_records(docx)
    if len(source_rows)<200:
        raise ValueError(f"only {len(source_rows)} Bright Pearls narration blocks parsed")

    bridge={}
    core={}
    aindex={}
    stats={cid:Counter() for cid in TARGETS}
    bridge_manifest={}

    for cid,meta in TARGETS.items():
        eb,ab=fetch(raw_url(meta["eng"])),fetch(raw_url(meta["ara"]))
        eng,emeta,edec=parse_lines(eb,f"eng-{cid}",cid)
        ara,ameta,adec=parse_lines(ab,f"ara-{cid}",cid)
        if set(eng)!=set(ara):
            # Integer ids must remain exactly paired; decimal supplements were intentionally removed.
            missing_en=sorted(set(ara)-set(eng))[:10]
            missing_ar=sorted(set(eng)-set(ara))[:10]
            raise ValueError(f"{cid}: bridge integer ids differ en/ar: {missing_en=} {missing_ar=}")
        eindex,_=make_english_index(eng)
        bridge[cid]={"eng":eng,"ara":ara,"eindex":eindex}
        core[cid]=load_core(cid)
        aindex[cid]=_build_core_index(core[cid])
        bridge_manifest[cid]={
            "english_path":meta["eng"],"arabic_path":meta["ara"],
            "english_sha256":sha(eb),"arabic_sha256":sha(ab),
            "integer_rows":len(eng),
            "english_decimal_rows_ignored":edec,
            "arabic_decimal_rows_ignored":adec,
            "english_metadata":{
                "name":emeta.get("name"),"book":emeta.get("book"),
                "author":emeta.get("author"),"language":emeta.get("language"),
            },
            "arabic_metadata":{
                "name":ameta.get("name"),"book":ameta.get("book"),
                "author":ameta.get("author"),"language":ameta.get("language"),
            },
        }

    proposals={cid:defaultdict(list) for cid in TARGETS}

    for source in source_rows:
        for cid in TARGETS:
            stats[cid]["source_rows_considered"]+=1
            bridge_id,em=best_english(
                source["text"],bridge[cid]["eng"],bridge[cid]["eindex"]
            )
            if bridge_id is None:
                stats[cid]["english_unmatched"]+=1
                continue
            stats[cid]["english_matched"]+=1

            arabic=bridge[cid]["ara"][bridge_id]
            am=_best_collection_match(arabic,aindex[cid])
            if am.get("status") not in {"exact","lexical"}:
                stats[cid]["arabic_unmatched"]+=1
                continue
            number=str(am["number"])
            st,ct=match_tokens(arabic),match_tokens(core[cid][number])
            ratio=min(len(st),len(ct))/max(1,max(len(st),len(ct)))
            if len(st)<8 or ratio<0.72:
                stats[cid]["arabic_split_or_length_rejected"]+=1
                continue

            text=source["text"].strip()
            proposals[cid][number].append({
                "collection":cid,
                "core_record_number":number,
                "language":"en",
                "text":text,
                "source":"IslamHouse.com — The Bright Pearls that the Compilers of the Six Books Agreed Upon",
                "source_page":PAGE,
                "source_paragraph_index":source["paragraph_index"],
                "source_reference_block":source["reference_block"],
                "bridge_evidence":{
                    "repository":BRIDGE_REPO,
                    "commit":BRIDGE_COMMIT,
                    "bridge_id":bridge_id,
                    "purpose":"identity-only; bridge wording is not republished",
                    "english_identity_sha256":sha(
                        " ".join(english_tokens(bridge[cid]["eng"][bridge_id])).encode("utf-8")
                    ),
                    "arabic_identity_sha256":sha(match_identity(arabic).encode("utf-8")),
                },
                "verification":{
                    "english_identity":em,
                    "arabic_match_method":am["status"],
                    "arabic_match_metrics":am.get("best"),
                    "arabic_length_ratio":ratio,
                    "core_arabic_sha256":sha(match_identity(core[cid][number]).encode("utf-8")),
                    "translation_sha256":sha(text.encode("utf-8")),
                },
            })

    accepted=[]
    accepted_counts={}
    for cid in TARGETS:
        rows=[]
        for number,items in sorted(proposals[cid].items(),key=lambda x:int(x[0])):
            # Same source text repeated twice is harmless; genuinely different IslamHouse texts
            # mapping onto one core record are ambiguous and are withheld.
            unique={x["verification"]["translation_sha256"]:x for x in items}
            if len(unique)!=1:
                stats[cid]["core_collision_quarantined"]+=1
                continue
            rows.append(next(iter(unique.values())))
        stats[cid]["accepted_rows"]=len(rows)
        accepted_counts[cid]=len(rows)
        accepted.extend(rows)

    diagnostic={
        "parsed_source_rows":len(source_rows),
        "accepted_counts":accepted_counts,
        "stats":{cid:dict(sorted(stats[cid].items())) for cid in TARGETS},
    }
    print("BRIGHT_PEARLS_GLOBAL_DIAGNOSTIC="+json.dumps(diagnostic,ensure_ascii=False))
    if sum(accepted_counts.values())<20:
        raise ValueError(f"suspiciously low Bright Pearls global acquisition: {accepted_counts}")

    out=a.output.resolve()
    if out.exists(): shutil.rmtree(out)
    out.mkdir(parents=True)
    p=out/"translations.jsonl"
    p.write_text(
        "".join(json.dumps(x,ensure_ascii=False,separators=(",",":"))+"\n" for x in accepted),
        encoding="utf-8"
    )

    manifest={
        "schema":2,
        "provider":"IslamHouse.com",
        "title":"The Bright Pearls that the Compilers of the Six Books Agreed Upon",
        "captured_on":"2026-09-27",
        "runtime_network_required":False,
        "normal_build_network_required":False,
        "source_page":PAGE,
        "source_download":DOCX_URL,
        "source_download_sha256":sha(docx),
        "source_policy_repository":POLICY_REPO,
        "source_policy_commit":POLICY_COMMIT,
        "bridge_repository":BRIDGE_REPO,
        "bridge_commit":BRIDGE_COMMIT,
        "docx_paragraph_count":len(all_paragraphs),
        "parsed_hadith_blocks":len(source_rows),
        "translation_record_count":len(accepted),
        "collection_record_counts":accepted_counts,
        "translations_sha256":sha(p.read_bytes()),
        "bridge":bridge_manifest,
        "verification_policy":(
            "Final text is unchanged IslamHouse Bright Pearls English. Printed cross-edition "
            "reference numbers are provenance only and are not used as local ids. Bright English "
            "must uniquely match one collection bridge row with >=4 shared exact five-token grams, "
            ">=68% five-gram coverage in both directions, >=70% token-sequence ratio and a >=5% "
            "best-match margin (unless bidirectional coverage is >=94%). The paired bridge Arabic "
            "must then map uniquely to the pinned local collection Arabic with >=72% length ratio. "
            "Number-only, semantic, AI, split/merge and collision mappings are rejected."
        ),
        "stats":{cid:dict(sorted(stats[cid].items())) for cid in TARGETS},
    }
    (out/"manifest.json").write_text(
        json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8"
    )
    (out/"README.md").write_text(
        "# IslamHouse Bright Pearls English local snapshot\n\n"
        "Verified build-local English rows for Abu Dawud and Tirmidhi from IslamHouse Bright "
        "Pearls. Final wording is IslamHouse text. The pinned bridge is identity-only and its "
        "wording is not installed. Normal app/content builds remain offline.\n",
        encoding="utf-8"
    )
    (out/"POLICY.md").write_text(
        "# IslamHouse republication policy evidence\n\n"
        f"Policy repository: {POLICY_REPO}\n\nPinned policy commit: {POLICY_COMMIT}\n\n"
        f"Material page: {PAGE}\n\n"
        "IslamHouse's official developer policy permits download, republication and offline app "
        "integration while preserving original text and attribution. The bridge is identity-only.\n",
        encoding="utf-8"
    )
    print(json.dumps(manifest,ensure_ascii=False,indent=2))

if __name__=="__main__": main()
