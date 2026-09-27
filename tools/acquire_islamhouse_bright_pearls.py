#!/usr/bin/env python3
"""Acquire IslamHouse Bright Pearls English for exact Six-Books identities.

Maintainer-only network tool. Normal Android/content builds MUST NOT call this script.

Final app wording comes only from IslamHouse's Bright Pearls DOCX. A pinned external
Arabic edition is used only as an identity bridge. For Abu Dawud, Tirmidhi, Nasa'i and Ibn Majah, an
explicit Bright Pearls reference number selects the cited Arabic bridge row, which must
map uniquely to the pinned local Arabic core. Bright Pearls explicitly says its displayed
wording is al-Bukhari's wording, so emitted rows are labelled as a Six-Books parallel
English rendering rather than an exact target-edition translation. Number-only, semantic,
AI, split/merge and collision mappings are rejected.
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
from collections import defaultdict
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
        "ara":"database/linebyline/ara-abudawud.txt",
        "label":"Sunan Abu Dawud",
    },
    "tirmidhi":{
        "ara":"database/linebyline/ara-tirmidhi.txt",
        "label":"Jami At-Tirmidhi",
    },
    "nasai":{
        "ara":"database/linebyline/ara-nasai.txt",
        "label":"Sunan An-Nasa'i",
    },
    "ibnmajah":{
        "ara":"database/linebyline/ara-ibnmajah.txt",
        "label":"Sunan Ibn Majah",
    },
}
NS="{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"

def sha_bytes(data): return hashlib.sha256(data).hexdigest()

def fetch(url):
    req=urllib.request.Request(url,headers={"User-Agent":"Aaris-Quran-SourceVault/1.0"})
    with urllib.request.urlopen(req,timeout=90) as r: data=r.read()
    if not data: raise ValueError("empty source: "+url)
    return data

def raw_bridge_url(path):
    return f"https://raw.githubusercontent.com/fawazahmed0/hadith-api/{BRIDGE_COMMIT}/{path}"

def parse_lines(data):
    out={}
    for no,raw in enumerate(data.decode("utf-8-sig").splitlines(),1):
        raw=raw.strip()
        if not raw: continue
        if raw.startswith("{"): break
        # Some editions append supplemental variants with ids such as 815.2 or 1433.3.
        # Bright Pearls cites integer Hadith numbers only, so these variants cannot be selected
        # by the source reference and are deliberately excluded from this bridge.
        if re.match(r"^\d+\.\d+\s*\|", raw):
            continue
        m=re.match(r"^(\d+)\s*\|\s*(.*)$",raw,re.S)
        if not m: raise ValueError(f"bad bridge line {no}: {raw[:80]!r}")
        key=int(m.group(1)); text=m.group(2).strip()
        if key in out or not text: raise ValueError(f"duplicate/empty bridge row {key}")
        out[key]=text
    return out

def docx_paragraphs(data):
    with zipfile.ZipFile(BytesIO(data)) as z:
        root=ET.fromstring(z.read("word/document.xml"))
    out=[]
    for p in root.iter(NS+"p"):
        text="".join(t.text or "" for t in p.iter(NS+"t"))
        text=re.sub(r"\s+"," ",text).strip()
        if text: out.append(text)
    return out

def ascii_fold(value):
    value=unicodedata.normalize("NFKD",value)
    value="".join(ch for ch in value if not unicodedata.combining(ch))
    value=(value.replace("‘","'").replace("’","'").replace("“",'"').replace("”",'"'))
    return value

def extract_reference(text,collection):
    t=ascii_fold(text)
    patterns={
        "abudawud": r"Sunan\s+Abu\s+Dawud.*?Hadith\s+no\.?\s*(\d+)",
        "tirmidhi": r"Jami[^A-Za-z0-9]*At-Tirmidhi.*?Hadith\s+no\.?\s*(\d+)",
        "nasai": r"Sunan\s+An[-\s]+Nasa'?i.*?Hadith\s+no\.?\s*(\d+)",
        "ibnmajah": r"Sunan\s+Ibn\s+Majah.*?Hadith\s+no\.?\s*(\d+)",
    }
    pat=patterns[collection]
    m=re.search(pat,t,re.I|re.S)
    return int(m.group(1)) if m else None

def bright_records(data):
    ps=docx_paragraphs(data)
    out=[]
    required_patterns=(
        r"sahih\s+al\s+bukhari",
        r"sahih\s+muslim",
        r"sunan\s+abu\s+dawud",
        r"jami\s+at\s+tirmidhi",
        r"sunan\s+an\s+nasa\s*i",
        r"sunan\s+ibn\s+majah",
    )
    for i,p in enumerate(ps):
        folded=re.sub(r"[^a-z]+"," ",ascii_fold(p).lower()).strip()
        refs={collection_id:extract_reference(p,collection_id) for collection_id in TARGETS}
        if not any(value is not None for value in refs.values()): continue
        # The book's core claim is agreement of all Six Books. Require the actual reference
        # paragraph to name all six before using its English rendering as parallel evidence.
        if not all(re.search(pattern, folded) for pattern in required_patterns):
            continue
        if i==0: continue
        text=ps[i-1].strip()
        if (
            not text or text.lower().startswith("chapter:")
            or len(english_tokens(text))<8
            or "Hadith no." in ascii_fold(text)
        ):
            continue
        out.append({"text":text,"refs":refs,"reference_block":p})
    return out,ps

def english_tokens(value):
    value=ascii_fold(str(value or "")).lower()
    value=re.sub(r"<[^>]+>"," ",value)
    value=re.sub(r"\b(?:pbuh|saws|saw)\b"," ",value)
    value=re.sub(r"[^a-z0-9']+"," ",value)
    return [x.strip("'") for x in value.split() if x.strip("'")]

def load_core(collection):
    inv=json.loads((CORE/"SOURCE.json").read_text(encoding="utf-8"))
    return plain_records(source_paths(CORE,str(inv["collections"][collection]["local"])))

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--output",type=Path,default=OUT)
    a=ap.parse_args()

    docx=fetch(DOCX_URL)
    records,paragraphs=bright_records(docx)
    # The DOCX contains ~410 paragraphs mentioning target collections, but many are
    # introductory/context/reference-only paragraphs. The structural probe found 270 actual
    # Hadith-text + reference-block pairs; fail only if that structure materially collapses.
    if len(records)<250: raise ValueError(f"only {len(records)} Bright Pearls records parsed")

    core={cid:load_core(cid) for cid in TARGETS}
    indexes={cid:_build_core_index(core[cid]) for cid in TARGETS}
    bridge={}
    bridge_hashes={}
    for cid,meta in TARGETS.items():
        ab=fetch(raw_bridge_url(meta["ara"]))
        ara=parse_lines(ab)
        bridge[cid]=ara
        bridge_hashes[cid]={
            "arabic_path":meta["ara"],
            "arabic_sha256":sha_bytes(ab),
            "arabic_rows":len(ara),
        }

    stats={cid:defaultdict(int) for cid in TARGETS}
    proposals={cid:defaultdict(list) for cid in TARGETS}

    for bright in records:
        for cid in TARGETS:
            ref=bright["refs"].get(cid)
            if ref is None:
                stats[cid]["no_reference"]+=1; continue
            stats[cid]["referenced"]+=1
            ara=bridge[cid].get(ref)
            if not ara:
                stats[cid]["bridge_missing"]+=1; continue

            am=_best_collection_match(ara,indexes[cid])
            if am.get("status") not in {"exact","lexical"}:
                stats[cid]["arabic_unmatched"]+=1; continue
            number=am["number"]
            st=match_tokens(ara); ct=match_tokens(core[cid][number])
            ratio=min(len(st),len(ct))/max(1,max(len(st),len(ct)))
            if len(st)<8 or ratio<0.72:
                stats[cid]["arabic_split_or_length_rejected"]+=1; continue

            text=bright["text"].strip()
            proposals[cid][number].append({
                "collection":cid,
                "core_record_number":number,
                "language":"en",
                "text":text,
                "source":"IslamHouse.com — The Bright Pearls that the Compilers of the Six Books Agreed Upon",
                "source_page":PAGE,
                "source_reference_number":ref,
                "rendering_scope":"six-books-parallel-bukhari-wording",
                "verification":{
                    "reference_block_sha256":hashlib.sha256(
                        bright["reference_block"].encode("utf-8")
                    ).hexdigest(),
                    "arabic_match_method":am["status"],
                    "arabic_match_metrics":am.get("best"),
                    "arabic_length_ratio":ratio,
                    "bridge_arabic_sha256":hashlib.sha256(match_identity(ara).encode("utf-8")).hexdigest(),
                    "core_arabic_sha256":hashlib.sha256(match_identity(core[cid][number]).encode("utf-8")).hexdigest(),
                    "translation_sha256":hashlib.sha256(text.encode("utf-8")).hexdigest(),
                },
            })

    accepted=[]
    accepted_counts={}
    for cid in TARGETS:
        rows=[]
        for number,items in sorted(proposals[cid].items(),key=lambda x:int(x[0])):
            unique={(x["source_reference_number"],x["verification"]["translation_sha256"]):x for x in items}
            if len(unique)!=1:
                stats[cid]["core_collision_quarantined"]+=1
                continue
            rows.append(next(iter(unique.values())))
        stats[cid]["accepted_rows"]=len(rows)
        accepted_counts[cid]=len(rows)
        accepted.extend(rows)

    diagnostic = {
        "accepted_counts": accepted_counts,
        "stats": {cid: dict(sorted(stats[cid].items())) for cid in TARGETS},
    }
    print("BRIGHT_PEARLS_DIAGNOSTIC=" + json.dumps(diagnostic, ensure_ascii=False), flush=True)
    if sum(accepted_counts.values())<40:
        raise ValueError(
            "suspiciously low Bright Pearls acquisition: "
            + json.dumps(diagnostic, ensure_ascii=False, sort_keys=True)
        )

    out=a.output.resolve()
    if out.exists(): shutil.rmtree(out)
    out.mkdir(parents=True)
    p=out/"translations.jsonl"
    p.write_text("".join(json.dumps(x,ensure_ascii=False,separators=(",",":"))+"\n" for x in accepted),encoding="utf-8")

    manifest={
        "schema":1,
        "provider":"IslamHouse.com",
        "title":"The Bright Pearls that the Compilers of the Six Books Agreed Upon",
        "captured_on":"2026-09-27",
        "runtime_network_required":False,
        "normal_build_network_required":False,
        "source_page":PAGE,
        "source_download":DOCX_URL,
        "source_download_sha256":sha_bytes(docx),
        "source_policy_repository":POLICY_REPO,
        "source_policy_commit":POLICY_COMMIT,
        "bridge_repository":BRIDGE_REPO,
        "bridge_commit":BRIDGE_COMMIT,
        "docx_paragraph_count":len(paragraphs),
        "parsed_hadith_blocks":len(records),
        "translation_record_count":len(accepted),
        "collection_record_counts":accepted_counts,
        "translations_sha256":hashlib.sha256(p.read_bytes()).hexdigest(),
        "bridge":bridge_hashes,
        "verification_policy":"Final text is unchanged IslamHouse Bright Pearls English. The source explicitly states that its displayed wording is al-Bukhari's wording while each accepted reference block names all Six Books and gives the Abu Dawud, Tirmidhi, Nasa'i and Ibn Majah Hadith numbers. That explicit reference selects a pinned Arabic bridge row, which must map uniquely to the local target collection Arabic with >=72% length ratio. Emitted rows are labelled six-books-parallel-bukhari-wording, not exact target-edition wording. Number-only mapping without Arabic identity, semantic matching, AI, split/merge and collisions are rejected.",
        "stats":{cid:dict(sorted(stats[cid].items())) for cid in TARGETS},
    }
    (out/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    (out/"README.md").write_text(
        "# IslamHouse Bright Pearls English local snapshot\n\n"
        "Verified build-local English rows for Abu Dawud, Tirmidhi, Nasa'i and Ibn Majah from IslamHouse Bright Pearls. "
        "Normal builds are offline; ambiguous or weak mappings are withheld.\n",
        encoding="utf-8")
    (out/"POLICY.md").write_text(
        "# IslamHouse republication policy evidence\n\n"
        f"Policy repository: {POLICY_REPO}\n\nPinned policy commit: {POLICY_COMMIT}\n\n"
        f"Material page: {PAGE}\n\n"
        "The bridge dataset is Arabic identity-only and its wording is not installed. "
        "Bright Pearls states that the displayed wording is al-Bukhari's wording; rows are "
        "therefore retained as Six-Books parallel English renderings with explicit provenance.\n",
        encoding="utf-8")
    print(json.dumps(manifest,ensure_ascii=False,indent=2))

if __name__=="__main__": main()
