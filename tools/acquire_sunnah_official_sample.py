#!/usr/bin/env python3
"""Acquire the official Sunnah.com API sample Bukhari translations once.

Network is maintainer-only. Normal Android/content builds never run this script.
The official sample DB's Arabic↔English URN pairing is preserved, but a translation
is emitted only after its Arabic witness maps uniquely and strongly to the pinned
Open-Hadith-Data Bukhari Arabic corpus. Ambiguous/split/short mappings are withheld.
"""
from __future__ import annotations
import argparse, hashlib, json, re, shutil, sys, urllib.request
from collections import defaultdict
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from prepare_open_hadith_data import plain_records, source_paths
from hadeethenc_core_links import _best_collection_match, _build_core_index, match_identity, match_tokens

COMMIT="c68ff8d0a1e7644da62a8661a89024062a7dfba2"
URL=f"https://raw.githubusercontent.com/sunnah-com/api/{COMMIT}/db/00-samplegitdb.sql"
REPO="https://github.com/sunnah-com/api"
OUT=ROOT/"source-vault"/"hadith"/"sunnah-official-sample"/"bukhari-en"
CORE=ROOT/"source-vault"/"hadith"/"open-hadith-data"

def fetch(url):
    req=urllib.request.Request(url,headers={"User-Agent":"Aaris-Quran-SourceVault/1.0"})
    with urllib.request.urlopen(req,timeout=90) as r: data=r.read()
    if not data: raise ValueError("empty download")
    return data

def unescape(s):
    out=[]; i=0; mp={"n":"\n","r":"\r","t":"\t","0":"\0","b":"\b","Z":"\x1a","'":"'","\"":"\"","\\":"\\"}
    while i<len(s):
        if s[i]=="\\" and i+1<len(s):
            i+=1; out.append(mp.get(s[i],s[i]))
        else: out.append(s[i])
        i+=1
    return "".join(out)

def value(raw):
    raw=raw.strip()
    if raw.upper()=="NULL": return None
    if len(raw)>=2 and raw[0]=="'" and raw[-1]=="'": return unescape(raw[1:-1])
    return raw

def rows(sql,table):
    marker=f"INSERT INTO \`{table}\` VALUES "
    p=sql.find(marker)
    if p<0: raise ValueError(f"missing {table}")
    p+=len(marker); result=[]; row=[]; field=[]; quote=False; esc=False; depth=0
    while p<len(sql):
        ch=sql[p]
        if quote:
            field.append(ch)
            if esc: esc=False
            elif ch=="\\": esc=True
            elif ch=="'": quote=False
        else:
            if ch=="'": quote=True; field.append(ch)
            elif ch=="(":
                if depth==0: row=[]; field=[]
                else: field.append(ch)
                depth+=1
            elif ch==")" and depth:
                depth-=1
                if depth==0: row.append(value("".join(field))); result.append(row); field=[]
                else: field.append(ch)
            elif ch=="," and depth==1:
                row.append(value("".join(field))); field=[]
            elif ch==";" and depth==0: break
            elif depth: field.append(ch)
        p+=1
    if not result: raise ValueError(f"no rows for {table}")
    return result

def clean_en(text):
    text=re.sub(r"<[^>]+>"," ",str(text or ""))
    text=text.replace("&quot;",'"').replace("&#39;","'").replace("&amp;","&")
    return re.sub(r"\s+"," ",text).strip()

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--output",type=Path,default=OUT); a=ap.parse_args()
    raw=fetch(URL); sql=raw.decode("utf-8")
    ar=rows(sql,"ArabicHadithTable"); en=rows(sql,"EnglishHadithTable")
    en_by={int(r[0]):r for r in en if len(r)>=15 and r[1]=="bukhari"}

    inv=json.loads((CORE/"SOURCE.json").read_text(encoding="utf-8"))
    meta=inv["collections"]["bukhari"]; core=plain_records(source_paths(CORE,str(meta["local"])))
    index=_build_core_index(core)

    proposals=defaultdict(list); stats=defaultdict(int)
    for r in ar:
        if len(r)<14 or r[1]!="bukhari": continue
        stats["official_arabic_rows"]+=1
        urn=int(r[0]); eurn=int(r[13]); er=en_by.get(eurn)
        if not er or int(er[14])!=urn:
            stats["asymmetric_pair_rejected"]+=1; continue
        text=clean_en(er[8])
        if not text or "see translation for" in text.lower():
            stats["empty_or_crossref_rejected"]+=1; continue
        m=_best_collection_match(str(r[8] or ""),index)
        if m.get("status") not in {"exact","lexical"}:
            stats["arabic_unmatched"]+=1; continue
        num=m["number"]; st=match_tokens(str(r[8] or "")); ct=match_tokens(core[num])
        ratio=min(len(st),len(ct))/max(1,max(len(st),len(ct)))
        if len(st)<8 or ratio<0.72:
            stats["split_or_length_rejected"]+=1; continue
        proposals[num].append({
            "collection":"bukhari","core_record_number":num,"language":"en","text":text,
            "source":"Sunnah.com official API sample database",
            "source_repository":REPO,"source_commit":COMMIT,
            "arabic_urn":urn,"english_urn":eurn,
            "source_hadith_number_ar":str(r[5]),"source_hadith_number_en":str(er[7]),
            "verification":{
                "arabic_match_method":m["status"],"arabic_match_metrics":m.get("best"),
                "arabic_length_ratio":ratio,
                "source_arabic_sha256":hashlib.sha256(match_identity(str(r[8] or "")).encode()).hexdigest(),
                "core_arabic_sha256":hashlib.sha256(match_identity(core[num]).encode()).hexdigest(),
                "translation_sha256":hashlib.sha256(text.encode()).hexdigest()
            }
        })
    accepted=[]
    for num,items in sorted(proposals.items(),key=lambda x:int(x[0])):
        uniq={(x["arabic_urn"],x["english_urn"]):x for x in items}
        if len(uniq)!=1: stats["core_collision_rejected"]+=1; continue
        accepted.append(next(iter(uniq.values())))
    stats["accepted_rows"]=len(accepted)
    if len(accepted)<250: raise ValueError(f"suspiciously low accepted count: {len(accepted)}")

    out=a.output.resolve()
    if out.exists(): shutil.rmtree(out)
    out.mkdir(parents=True)
    p=out/"translations.jsonl"
    p.write_text("".join(json.dumps(x,ensure_ascii=False,separators=(",",":"))+"\n" for x in accepted),encoding="utf-8")
    manifest={
        "schema":1,"provider":"Sunnah.com official API repository sample database",
        "collection":"bukhari","language":"en","captured_on":"2026-09-27",
        "source_repository":REPO,"source_commit":COMMIT,"source_path":"db/00-samplegitdb.sql",
        "source_url":URL,"source_sha256":hashlib.sha256(raw).hexdigest(),
        "runtime_network_required":False,"normal_build_network_required":False,
        "translation_record_count":len(accepted),
        "translations_sha256":hashlib.sha256(p.read_bytes()).hexdigest(),
        "verification_policy":"Official Arabic↔English URN pairing plus unique deterministic Arabic lexical identity to the pinned local Bukhari corpus; source/core Arabic length ratio >=72%; no number-only, semantic, AI, split/merge or collision mapping.",
        "stats":dict(sorted(stats.items()))
    }
    (out/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    (out/"README.md").write_text(
        "# Sunnah.com official API sample — Bukhari English\n\n"
        "One-time normalized source snapshot from the official public Sunnah.com API repository sample DB. "
        "Normal app/content builds are offline. Ambiguous and split/merge mappings are withheld.\n",
        encoding="utf-8")
    print(json.dumps(manifest,ensure_ascii=False,indent=2))

if __name__=="__main__": main()
