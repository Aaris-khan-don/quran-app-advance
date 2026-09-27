#!/usr/bin/env python3
"""Acquire IslamHouse Bright Pearls English as a verified six-books fallback source.

Maintainer-only network script. Normal Android/content builds MUST NOT call it.

Identity chain:
  IslamHouse Bright Pearls unchanged English
    -> unique lexical match to pinned Bukhari English identity bridge
    -> paired Bukhari Arabic from the same pinned bridge row
    -> deterministic Arabic lexical identity into local core collections

The identity bridge wording is never emitted into the app. Number-only, semantic/AI,
ambiguous and collision mappings are rejected.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import shutil
import sys
import unicodedata
import urllib.request
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from html.parser import HTMLParser
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from prepare_open_hadith_data import plain_records, source_paths
from hadeethenc_core_links import _best_collection_match, _build_core_index, match_identity, match_tokens

PAGE="https://islamhouse.com/read/en/the-bright-pearls-that-the-compilers-of-the-six-books-agreed-upon-2830581"
POLICY_REPO="https://github.com/IslamHouse-API/multilingual-quran-hadith-islamic-content-database-api-hub"
POLICY_COMMIT="2d8afef6ad3b994f2e21f06671497157b0b8cf1e"
BRIDGE_REPO="https://github.com/fawazahmed0/hadith-api"
BRIDGE_COMMIT="df57907be35291c91ad6a6691180e22ca9920784"
BRIDGE_BASE=f"https://raw.githubusercontent.com/fawazahmed0/hadith-api/{BRIDGE_COMMIT}/database/linebyline"
BRIDGE_EN=f"{BRIDGE_BASE}/eng-bukhari.txt"
BRIDGE_AR=f"{BRIDGE_BASE}/ara-bukhari.txt"
DEFAULT_OUT=ROOT/"source-vault"/"hadith"/"islamhouse"/"bright-pearls-sixbooks-en"
CORE=ROOT/"source-vault"/"hadith"/"open-hadith-data"
TARGETS=("abudawud","tirmidhi","nasai","ibnmajah")

def sha_bytes(data):
    return hashlib.sha256(data).hexdigest()

def fetch(url):
    req=urllib.request.Request(url,headers={"User-Agent":"Aaris-Quran-SourceVault/1.0"})
    with urllib.request.urlopen(req,timeout=120) as r:
        data=r.read()
    if not data:
        raise ValueError(f"empty download: {url}")
    return data

class VisibleText(HTMLParser):
    BLOCK={"p","div","section","article","li","br","h1","h2","h3","h4","h5","h6","tr","td"}
    SKIP={"script","style","noscript","svg"}
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts=[]; self.skip=0
    def handle_starttag(self,tag,attrs):
        tag=tag.lower()
        if tag in self.SKIP: self.skip+=1
        if not self.skip and tag in self.BLOCK: self.parts.append("\n")
    def handle_endtag(self,tag):
        tag=tag.lower()
        if tag in self.SKIP and self.skip: self.skip-=1
        if not self.skip and tag in self.BLOCK: self.parts.append("\n")
    def handle_data(self,data):
        if not self.skip: self.parts.append(data)
    def text(self):
        s=html.unescape("".join(self.parts)).replace("\u00ad","").replace("\u200b","")
        s=re.sub(r"[ \t\r\f\v]+"," ",s)
        s=re.sub(r" *\n *","\n",s)
        s=re.sub(r"\n{3,}","\n\n",s)
        return s.strip()

def page_text(data):
    p=VisibleText(); p.feed(data.decode("utf-8",errors="strict")); return p.text()

LABELS={
    "bukhari":r"Sah[iī]h\s+Al[- ]Bukh[aā]r[iī]",
    "muslim":r"Sah[iī]h\s+Muslim",
    "abudawud":r"Sunan\s+Abu\s+D[aā]w[uū]d",
    "tirmidhi":r"J[aā]mi[‘'’]?\s+(?:At|Al)?[- ]?Tirmidh[iī]",
    "nasai":r"Sunan\s+(?:An|Al)?[- ]?Nas[aā][’'iī]+",
    "ibnmajah":r"Sunan\s+Ibn\s+M[aā]jah",
}
REF_RE=re.compile(
    LABELS["bukhari"]+r".*?"+LABELS["muslim"]+r".*?"+
    LABELS["abudawud"]+r".*?"+LABELS["tirmidhi"]+r".*?"+
    LABELS["nasai"]+r".*?"+LABELS["ibnmajah"]+
    r".*?Had[iī]th\s+no\.?\s*[:.]?\s*[0-9٠-٩۰-۹, ]+\.?",
    re.I|re.S,
)

def clean_gap(value):
    lines=[]
    for raw in value.splitlines():
        line=re.sub(r"\s+"," ",raw).strip()
        if not line: continue
        low=line.lower()
        if low.startswith(("book of ","book on ","chapter:","chapter ","introduction","the bright pearls")):
            continue
        if re.fullmatch(r"\d+",line): continue
        lines.append(line)
    s=" ".join(lines)
    s=re.sub(r"\s+"," ",s).strip()
    if len(s.split())<10: return ""
    return s

def source_entries(data):
    text=page_text(data)
    start=text.find("Book of Faith")
    if start>0: text=text[start:]
    refs=list(REF_RE.finditer(text))
    if len(refs)<100:
        raise ValueError(f"Bright Pearls parser found only {len(refs)} six-book reference blocks")
    rows=[]; prev_end=0
    for idx,m in enumerate(refs,1):
        body=clean_gap(text[prev_end:m.start()])
        prev_end=m.end()
        if not body: continue
        rows.append({
            "source_entry":idx,
            "text":body,
            "reference_block":re.sub(r"\s+"," ",m.group(0)).strip(),
        })
    dedup={}
    for row in rows:
        key=english_identity(row["text"])
        if len(key.split())<10: continue
        dedup.setdefault(key,row)
    result=list(dedup.values())
    if len(result)<100:
        raise ValueError(f"Bright Pearls parser kept only {len(result)} source entries")
    return result

def parse_bridge(data,expected_name):
    lines=data.decode("utf-8-sig").splitlines()
    out={}; meta_start=None
    for no,raw in enumerate(lines,1):
        s=raw.strip()
        if not s: continue
        if s.startswith("{"):
            meta_start=no-1; break
        m=re.match(r"^(\d+(?:\.\d+)?)\s*\|\s*(.*)$",s,re.S)
        if not m: raise ValueError(f"bad bridge line {no} in {expected_name}")
        key=m.group(1); val=m.group(2).strip()
        if not val or key in out: raise ValueError(f"empty/duplicate bridge row {no}")
        out[key]=val
    if meta_start is None: raise ValueError(f"metadata trailer missing: {expected_name}")
    meta=json.loads("\n".join(lines[meta_start:]).strip())
    if meta.get("name")!=expected_name or meta.get("book")!="bukhari":
        raise ValueError(f"unexpected bridge metadata for {expected_name}")
    return out,meta

STOP={
    "the","and","that","this","with","from","were","was","are","for","his","her","him","she",
    "they","their","them","you","your","who","what","when","then","than","into","upon","said",
    "reported","narrated","prophet","messenger","allah","peace","blessings","may","be","of","to",
    "in","a","an","is","it","as","he","i","we","on","not","or","by","at","will","had","has",
}

def etokens(value):
    value=html.unescape(str(value or ""))
    value=unicodedata.normalize("NFKD",value).lower()
    value="".join(ch for ch in value if not unicodedata.category(ch).startswith("M"))
    value=value.replace("’","'").replace("‘","'").replace(chr(96),"'")
    value=re.sub(r"\b(?:pbuh|saws|saw)\b"," ",value)
    value=re.sub(r"[^a-z0-9']+"," ",value)
    return [x.strip("'") for x in value.split() if x.strip("'")]

def english_identity(value):
    return " ".join(etokens(value))

def trigrams(tokens):
    return {tuple(tokens[i:i+3]) for i in range(max(0,len(tokens)-2))}

def make_english_index(rows):
    token_index=defaultdict(set); cache={}
    for hid,text in rows.items():
        toks=etokens(text); cache[hid]=toks
        for tok in set(toks):
            if len(tok)>=4 and tok not in STOP:
                token_index[tok].add(hid)
    return cache,token_index

def score_english(source,cand):
    a=etokens(source); b=etokens(cand)
    if len(a)<8 or len(b)<8: return {"score":0.0}
    aset={x for x in a if len(x)>=3 and x not in STOP}
    bset={x for x in b if len(x)>=3 and x not in STOP}
    inter=len(aset&bset)
    jacc=inter/max(1,len(aset|bset))
    cov_a=inter/max(1,len(aset)); cov_b=inter/max(1,len(bset))
    ag=trigrams(a); bg=trigrams(b); shared=len(ag&bg)
    tri_a=shared/max(1,len(ag)); tri_b=shared/max(1,len(bg))
    seq=SequenceMatcher(None,a,b,autojunk=False).ratio()
    score=0.30*jacc+0.20*min(cov_a,cov_b)+0.20*min(tri_a,tri_b)+0.30*seq
    return {
        "score":score,"token_jaccard":jacc,"source_token_coverage":cov_a,
        "candidate_token_coverage":cov_b,"source_trigram_coverage":tri_a,
        "candidate_trigram_coverage":tri_b,"sequence_ratio":seq,
        "source_tokens":len(a),"candidate_tokens":len(b),
    }

def best_bukhari(source,rows,index):
    stoks=etokens(source)
    useful={x for x in stoks if len(x)>=4 and x not in STOP and x in index}
    anchors=sorted(useful,key=lambda x:(len(index[x]),x))[:10]
    candidates=set()
    for token in anchors: candidates.update(index[token])
    if not candidates: return None,{"status":"no_candidates"}
    ranked=[]
    for hid in candidates:
        m=score_english(source,rows[hid]); ranked.append((m["score"],hid,m))
    ranked.sort(key=lambda x:(-x[0],x[1]))
    best=ranked[0]; second=ranked[1][0] if len(ranked)>1 else 0.0
    m=dict(best[2]); m["margin"]=best[0]-second; m["candidate_count"]=len(candidates)
    strong=(
        m["score"]>=0.47 and m["sequence_ratio"]>=0.45
        and m["source_token_coverage"]>=0.42
        and (m["margin"]>=0.055 or m["score"]>=0.68)
    )
    return (best[1],{**m,"status":"matched"}) if strong else (
        None,{**m,"status":"weak_or_ambiguous","best_id":best[1]}
    )

def load_core():
    inv=json.loads((CORE/"SOURCE.json").read_text(encoding="utf-8"))
    result={}
    for cid in TARGETS:
        meta=inv["collections"][cid]
        result[cid]=plain_records(source_paths(CORE,str(meta["local"])))
    return result

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--output",type=Path,default=DEFAULT_OUT); args=ap.parse_args()
    page_bytes=fetch(PAGE); en_bytes=fetch(BRIDGE_EN); ar_bytes=fetch(BRIDGE_AR)
    entries=source_entries(page_bytes)
    eng,eng_meta=parse_bridge(en_bytes,"eng-bukhari")
    ara,ara_meta=parse_bridge(ar_bytes,"ara-bukhari")
    paired={k for k in eng if k in ara}
    if len(paired)<6000: raise ValueError(f"only {len(paired)} paired Bukhari bridge rows")
    eng={k:v for k,v in eng.items() if k in paired}
    _,eindex=make_english_index(eng)

    core=load_core()
    core_indexes={cid:_build_core_index(rows) for cid,rows in core.items()}
    stats=Counter({"source_entries":len(entries),"bridge_pairs":len(paired)})
    proposals=defaultdict(list)

    for entry in entries:
        bid,em=best_bukhari(entry["text"],eng,eindex)
        if bid is None:
            stats["source_english_unmatched"]+=1; continue
        stats["source_english_matched"]+=1
        source_ar=ara[bid]
        if len(match_tokens(source_ar))<8:
            stats["short_arabic_anchor_rejected"]+=1; continue

        for cid in TARGETS:
            am=_best_collection_match(source_ar,core_indexes[cid])
            if am.get("status") not in {"exact","lexical"}:
                stats[f"{cid}_arabic_unmatched"]+=1; continue
            num=am["number"]
            st=match_tokens(source_ar); ct=match_tokens(core[cid][num])
            ratio=min(len(st),len(ct))/max(1,max(len(st),len(ct)))
            if ratio<0.45:
                stats[f"{cid}_length_rejected"]+=1; continue
            text=re.sub(r"\s+"," ",entry["text"]).strip()
            row={
                "collection":cid,"core_record_number":num,"language":"en","text":text,
                "source":"IslamHouse.com — The Bright Pearls that the Compilers of the Six Books Agreed Upon",
                "source_page":PAGE,"source_entry":entry["source_entry"],
                "source_reference_block":entry["reference_block"],
                "bridge_evidence":{
                    "repository":BRIDGE_REPO,"commit":BRIDGE_COMMIT,
                    "bukhari_bridge_id":bid,
                },
                "verification":{
                    "english_match":em,
                    "arabic_match_method":am["status"],
                    "arabic_match_metrics":am.get("best"),
                    "arabic_length_ratio":ratio,
                    "source_bukhari_arabic_sha256":hashlib.sha256(
                        match_identity(source_ar).encode("utf-8")).hexdigest(),
                    "core_arabic_sha256":hashlib.sha256(
                        match_identity(core[cid][num]).encode("utf-8")).hexdigest(),
                    "translation_sha256":hashlib.sha256(text.encode("utf-8")).hexdigest(),
                },
            }
            proposals[(cid,num)].append(row)

    accepted=[]
    for key,items in sorted(proposals.items(),key=lambda x:(TARGETS.index(x[0][0]),int(x[0][1]))):
        uniq={(x["source_entry"],x["bridge_evidence"]["bukhari_bridge_id"]):x for x in items}
        if len(uniq)!=1:
            stats[f"{key[0]}_collision_quarantined"]+=1; continue
        accepted.append(next(iter(uniq.values())))
        stats[f"{key[0]}_accepted"]+=1
    stats["accepted_rows"]=len(accepted)
    # The source is intentionally a conservative common-Hadith supplement, not a full dump.
    # Keep all identity thresholds strict; this floor only detects a broken parser/source.
    if len(accepted)<20:
        raise ValueError(f"only {len(accepted)} safe Bright Pearls mappings survived")

    out=args.output.resolve()
    if out.exists(): shutil.rmtree(out)
    out.mkdir(parents=True)
    p=out/"translations.jsonl"
    p.write_text("".join(json.dumps(x,ensure_ascii=False,separators=(",",":"))+"\n" for x in accepted),encoding="utf-8")
    manifest={
        "schema":1,
        "provider":"IslamHouse.com",
        "work":"The Bright Pearls that the Compilers of the Six Books Agreed Upon",
        "language":"en",
        "captured_on":"2026-09-27",
        "runtime_network_required":False,
        "normal_build_network_required":False,
        "source_page":PAGE,
        "source_page_sha256":sha_bytes(page_bytes),
        "source_policy_repository":POLICY_REPO,
        "source_policy_commit":POLICY_COMMIT,
        "bridge_repository":BRIDGE_REPO,
        "bridge_commit":BRIDGE_COMMIT,
        "bridge_english_path":"database/linebyline/eng-bukhari.txt",
        "bridge_arabic_path":"database/linebyline/ara-bukhari.txt",
        "bridge_english_sha256":sha_bytes(en_bytes),
        "bridge_arabic_sha256":sha_bytes(ar_bytes),
        "source_entry_count":len(entries),
        "translation_record_count":len(accepted),
        "collection_translation_counts":{
            cid:sum(1 for x in accepted if x["collection"]==cid) for cid in TARGETS
        },
        "translations_sha256":hashlib.sha256(p.read_bytes()).hexdigest(),
        "verification_policy":(
            "Final English is unchanged IslamHouse Bright Pearls text. Each source entry must "
            "uniquely match the pinned Bukhari English identity bridge by lexical/sequence evidence; "
            "the paired Bukhari Arabic then must resolve deterministically into a target local core "
            "record with >=45% full-record token-length agreement. Bridge wording is identity-only "
            "and is never installed. Number-only, semantic/AI, weak, ambiguous and collision mappings "
            "are rejected."
        ),
        "stats":dict(sorted(stats.items())),
    }
    (out/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    (out/"README.md").write_text(
        "# IslamHouse Bright Pearls — verified six-books English fallback\n\n"
        "Build-local normalized rows from the official IslamHouse reading page. "
        "The English wording is preserved unchanged. A pinned Bukhari English/Arabic dataset is "
        "used only as an identity bridge; its wording is not installed. Normal app/content builds "
        "are fully offline.\n",encoding="utf-8")
    (out/"POLICY.md").write_text(
        "# IslamHouse republication policy evidence\n\n"
        "IslamHouse permits downloading, republishing, offline storage and app integration when "
        "the original text and source/author/translator metadata are preserved.\n\n"
        f"Policy repository: {POLICY_REPO}\n\nPinned policy commit: {POLICY_COMMIT}\n\n"
        f"Material page: {PAGE}\n",encoding="utf-8")
    print(json.dumps(manifest,ensure_ascii=False,indent=2))

if __name__=="__main__": main()
