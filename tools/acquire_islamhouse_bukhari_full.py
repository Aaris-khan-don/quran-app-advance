#!/usr/bin/env python3
"""Acquire IslamHouse Sahih Bukhari English into the local source-vault.

Final display text comes only from IslamHouse. A pinned Arabic/English mirror is used
transiently as an identity bridge. Normal builds never run this network-enabled script.
"""
from __future__ import annotations
import argparse, hashlib, html, json, re, shutil, sys, unicodedata, urllib.request, zipfile
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from html.parser import HTMLParser
from io import BytesIO
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from prepare_open_hadith_data import plain_records, source_paths
from hadeethenc_core_links import _best_collection_match, _build_core_index, match_identity, match_tokens

PAGE="https://islamhouse.com/en/books/70510/"
EPUB="https://d1.islamhouse.com/data/en/ih_books/ebook/en_translation_of_sahih_bukhari.epub"
POLICY_REPO="https://github.com/IslamHouse-API/multilingual-quran-hadith-islamic-content-database-api-hub"
POLICY_COMMIT="2d8afef6ad3b994f2e21f06671497157b0b8cf1e"
BRIDGE_REPO="https://github.com/fawazahmed0/hadith-api"
BRIDGE_COMMIT="df57907be35291c91ad6a6691180e22ca9920784"
BRIDGE_EN=f"https://raw.githubusercontent.com/fawazahmed0/hadith-api/{BRIDGE_COMMIT}/database/linebyline/eng-bukhari.txt"
BRIDGE_AR=f"https://raw.githubusercontent.com/fawazahmed0/hadith-api/{BRIDGE_COMMIT}/database/linebyline/ara-bukhari.txt"
OUT=ROOT/"source-vault"/"hadith"/"islamhouse"/"bukhari-en-full"
CORE=ROOT/"source-vault"/"hadith"/"open-hadith-data"

def fetch(url):
    req=urllib.request.Request(url,headers={"User-Agent":"Aaris-Quran-SourceVault/1.0"})
    with urllib.request.urlopen(req,timeout=120) as r: data=r.read()
    if not data: raise ValueError("empty download: "+url)
    return data

def sha(data): return hashlib.sha256(data).hexdigest()

class Extractor(HTMLParser):
    blocks={"p","div","br","h1","h2","h3","h4","h5","h6","li","tr","td","section","article","blockquote"}
    def __init__(self): super().__init__(convert_charrefs=True); self.parts=[]
    def handle_starttag(self,tag,attrs):
        if tag.lower() in self.blocks: self.parts.append("\n")
    def handle_endtag(self,tag):
        if tag.lower() in self.blocks: self.parts.append("\n")
    def handle_data(self,data): self.parts.append(data)
    def value(self):
        s="".join(self.parts).replace("\u00ad","").replace("\u200b","")
        s=re.sub(r"[ \t\r\f\v]+"," ",s); s=re.sub(r" *\n *","\n",s)
        return re.sub(r"\n{3,}","\n\n",s).strip()

def html_text(raw):
    for enc in ("utf-8","utf-8-sig","windows-1252"):
        try: text=raw.decode(enc); break
        except UnicodeDecodeError: pass
    else: text=raw.decode("utf-8",errors="replace")
    p=Extractor(); p.feed(text); return p.value()

header=re.compile(r"Volume\s+0*(\d+)\s*,\s*Book\s+0*(\d+)\s*,\s*(?:Number|Hadith)\s+0*(\d+)\s*:",re.I)

def parse_epub(data):
    chunks=[]
    with zipfile.ZipFile(BytesIO(data)) as z:
        names=[n for n in z.namelist() if re.search(r"\.(?:x?html?|htm)$",n,re.I) and "toc" not in n.lower() and "nav" not in n.lower()]
        for n in sorted(names): chunks.append(html_text(z.read(n)))
    text="\n\n".join(chunks); marks=list(header.finditer(text)); out=[]; seen=set()
    for i,m in enumerate(marks):
        end=marks[i+1].start() if i+1<len(marks) else len(text)
        body=text[m.end():end].strip()
        lines=body.splitlines()
        while lines and re.match(r"^\s*(?:chapter\s+\d+\s*:?.*|book\s+\d+\s*:?.*)\s*$",lines[-1],re.I): lines.pop()
        body=re.sub(r"\n{3,}","\n\n","\n".join(lines).strip())
        if not body: continue
        row={"volume":int(m.group(1)),"book":int(m.group(2)),"number":int(m.group(3)),"text":body}
        key=(row["volume"],row["book"],row["number"],sha(body.encode()))
        if key not in seen: seen.add(key); out.append(row)
    return out

def parse_lines(data, expected_name):
    """Parse numbered Hadith rows plus the source file's JSON metadata trailer.

    The trailer is accepted only after all numbered rows and must identify the expected
    edition/book. Any malformed content before it, invalid JSON, or unexpected metadata fails.
    """
    lines=data.decode("utf-8-sig").splitlines()
    out={}
    metadata_start=None
    for no,raw in enumerate(lines,1):
        stripped=raw.strip()
        if not stripped:
            continue
        if stripped.startswith("{"):
            metadata_start=no-1
            break
        m=re.match(r"^(\d+(?:\.\d+)?)\s*\|\s*(.*)$",stripped,re.S)
        if not m:
            raise ValueError(f"bad bridge line {no}")
        key=m.group(1); val=m.group(2).strip()
        if not val or key in out:
            raise ValueError(f"empty/duplicate bridge line {no}")
        out[key]=val

    if metadata_start is None:
        raise ValueError(f"bridge metadata trailer missing for {expected_name}")
    trailer="\n".join(lines[metadata_start:]).strip()
    try:
        metadata=json.loads(trailer)
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid bridge metadata trailer for {expected_name}: {exc}") from exc
    if metadata.get("name") != expected_name or metadata.get("book") != "bukhari":
        raise ValueError(
            f"unexpected bridge metadata for {expected_name}: "
            f"{metadata.get('name')}/{metadata.get('book')}"
        )
    return out, metadata

def etokens(value):
    value=html.unescape(str(value or ""))
    value=unicodedata.normalize("NFKD",value).lower()
    value="".join(ch for ch in value if not unicodedata.category(ch).startswith("M"))
    value=value.replace("’","'").replace("‘","'").replace(chr(96),"'")
    value=re.sub(r"\b(?:peace be upon him|may peace be upon him|pbuh|saws|saw)\b"," ",value)
    value=re.sub(r"[^a-z0-9']+"," ",value)
    return [x.strip("'") for x in value.split() if x.strip("'")]

def grams(tokens,n=5): return [tuple(tokens[i:i+n]) for i in range(max(0,len(tokens)-n+1))]

def emetrics(a,b):
    x,y=etokens(a),etokens(b)
    if len(x)<8 or len(y)<8: return {"score":0.0,"source_coverage":0.0,"candidate_coverage":0.0,"sequence_ratio":0.0}
    gx,gy=set(grams(x)),set(grams(y)); common=len(gx&gy)
    sc=common/max(1,len(gx)); cc=common/max(1,len(gy)); sr=SequenceMatcher(None,x,y,autojunk=False).ratio()
    return {"score":min(sc,cc)*0.78+sr*0.22,"source_coverage":sc,"candidate_coverage":cc,"sequence_ratio":sr,"source_tokens":len(x),"candidate_tokens":len(y)}

def make_index(records):
    index=defaultdict(list)
    for i,row in enumerate(records):
        for g in set(grams(etokens(row["text"]))): index[g].append(i)
    return index

def best_english(source,records,index):
    toks=etokens(source); gs=list(dict.fromkeys(grams(toks)))
    if len(toks)<8 or not gs: return None,{"status":"too_short"}
    votes=Counter()
    useful=sorted((g for g in gs if g in index),key=lambda g:(len(index[g]),g))[:80]
    for g in useful:
        for i in index[g]: votes[i]+=1
    if not votes: return None,{"status":"no_candidate"}
    ranked=[]
    for i,_ in votes.most_common(20):
        m=emetrics(source,records[i]["text"]); ranked.append((m["score"],i,m))
    ranked.sort(key=lambda x:(-x[0],records[x[1]]["volume"],records[x[1]]["book"],records[x[1]]["number"]))
    score,i,m=ranked[0]; second=ranked[1][0] if len(ranked)>1 else 0.0
    m=dict(m); m["margin"]=score-second; m["anchor_votes"]=votes[i]
    ok=m["source_coverage"]>=0.72 and m["candidate_coverage"]>=0.72 and m["sequence_ratio"]>=0.72 and (m["margin"]>=0.055 or min(m["source_coverage"],m["candidate_coverage"])>=0.94)
    m["status"]="matched" if ok else "weak_or_ambiguous"
    return (records[i],m) if ok else (None,m)

def load_core(source):
    inv=json.loads((source/"SOURCE.json").read_text(encoding="utf-8")); meta=inv["collections"]["bukhari"]
    return plain_records(source_paths(source,str(meta["local"])))

def clean(value):
    value=str(value or "").replace("\u00ad",""); value=re.sub(r"[ \t\r\f\v]+"," ",value)
    value=re.sub(r" *\n *","\n",value); return re.sub(r"\n{3,}","\n\n",value).strip()

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--output",type=Path,default=OUT); ap.add_argument("--core-source",type=Path,default=CORE); a=ap.parse_args()
    epub_bytes,eng_bytes,ar_bytes=fetch(EPUB),fetch(BRIDGE_EN),fetch(BRIDGE_AR)
    epub=parse_epub(epub_bytes)
    if len(epub)<5000: raise ValueError(f"EPUB parser found only {len(epub)} records")
    eng,eng_meta=parse_lines(eng_bytes,"eng-bukhari")
    ara,ara_meta=parse_lines(ar_bytes,"ara-bukhari")
    paired=sorted(set(eng)&set(ara))
    if len(paired)<5000: raise ValueError(f"only {len(paired)} bridge pairs")
    core=load_core(a.core_source.resolve()); aindex=_build_core_index(core); eindex=make_index(epub)
    if eng_meta.get("author") != "Abdul Hamid Siddiqui":
        raise ValueError("unexpected English bridge author metadata")
    if eng_meta.get("language") != "English" or ara_meta.get("language") != "Arabic":
        raise ValueError("unexpected bridge language metadata")
    stats=Counter({
        "epub_records":len(epub),
        "bridge_english_rows":len(eng),
        "bridge_arabic_rows":len(ara),
        "bridge_paired_rows":len(paired),
    })
    proposals=defaultdict(list)
    for bid in paired:
        ih,em=best_english(eng[bid],epub,eindex)
        if ih is None: stats["english_unmatched"]+=1; continue
        stats["english_matched"]+=1
        am=_best_collection_match(ara[bid],aindex)
        if am.get("status") not in {"exact","lexical"}: stats["arabic_unmatched"]+=1; continue
        number=str(am["number"]); st,ct=match_tokens(ara[bid]),match_tokens(core[number])
        ratio=min(len(st),len(ct))/max(1,max(len(st),len(ct)))
        if len(st)<8 or ratio<0.72: stats["arabic_split_or_length_rejected"]+=1; continue
        text=clean(ih["text"])
        if len(etokens(text))<8: stats["translation_too_short"]+=1; continue
        th=sha(text.encode())
        proposals[number].append({
            "collection":"bukhari","core_record_number":number,"language":"en","text":text,
            "translator":"M. Muhsin Khan","source":"IslamHouse.com","source_page":PAGE,"source_download":EPUB,
            "source_record":{"volume":ih["volume"],"book":ih["book"],"number":ih["number"]},
            "bridge_evidence":{"repository":BRIDGE_REPO,"commit":BRIDGE_COMMIT,"bridge_id":bid,"purpose":"identity-only; bridge wording is not republished","english_identity_sha256":sha(" ".join(etokens(eng[bid])).encode()),"arabic_identity_sha256":sha(match_identity(ara[bid]).encode())},
            "verification":{"english":em,"arabic_match_method":am["status"],"arabic_match_metrics":am.get("best"),"arabic_length_ratio":ratio,"core_arabic_sha256":sha(match_identity(core[number]).encode()),"translation_sha256":th},
        })
    accepted=[]
    for number,rows in sorted(proposals.items(),key=lambda x:int(x[0])):
        unique={(r["source_record"]["volume"],r["source_record"]["book"],r["source_record"]["number"],r["verification"]["translation_sha256"]):r for r in rows}
        if len(unique)!=1: stats["core_collision_quarantined"]+=1; continue
        accepted.append(next(iter(unique.values())))
    stats["accepted_rows"]=len(accepted)
    if len(accepted)<3500: raise ValueError(f"only {len(accepted)} translations survived identity gates")
    out=a.output.resolve()
    if out.exists(): shutil.rmtree(out)
    out.mkdir(parents=True)
    p=out/"translations.jsonl"
    p.write_text("".join(json.dumps(r,ensure_ascii=False,separators=(",",":"))+"\n" for r in accepted),encoding="utf-8")
    manifest={
        "schema":1,"provider":"IslamHouse.com","collection":"bukhari","language":"en","translator":"M. Muhsin Khan","captured_on":"2026-09-27",
        "runtime_network_required":False,"normal_build_network_required":False,
        "source_page":PAGE,"source_download":EPUB,"source_download_sha256":sha(epub_bytes),
        "source_policy_repository":POLICY_REPO,"source_policy_commit":POLICY_COMMIT,
        "bridge_repository":BRIDGE_REPO,"bridge_commit":BRIDGE_COMMIT,
        "bridge_english_path":"database/linebyline/eng-bukhari.txt","bridge_arabic_path":"database/linebyline/ara-bukhari.txt",
        "bridge_english_sha256":sha(eng_bytes),"bridge_arabic_sha256":sha(ar_bytes),
        "islamhouse_epub_record_count":len(epub),"translation_record_count":len(accepted),"translations_sha256":sha(p.read_bytes()),
        "verification_policy":"Final text is unchanged IslamHouse M. Muhsin Khan English. Bridge English must uniquely match IslamHouse by >=72% bidirectional 5-gram coverage, >=72% token sequence ratio and uniqueness margin (or >=94% bidirectional coverage); paired bridge Arabic must uniquely map to pinned local Muslim Arabic with >=72% length ratio. Number-only, semantic, AI, split/merge and ambiguous mappings are rejected.",
        "stats":dict(sorted(stats.items())),
    }
    (out/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    (out/"POLICY.md").write_text("# IslamHouse republication policy evidence\n\nIslamHouse's official developer API hub permits download, republication, offline storage and app integration when original text and source/author/translator attribution are preserved.\n\nPolicy repository: "+POLICY_REPO+"\n\nPinned policy commit: "+POLICY_COMMIT+"\n\nMaterial page: "+PAGE+"\n\nThe bridge dataset is identity-only and its wording is not installed.\n",encoding="utf-8")
    (out/"README.md").write_text("# IslamHouse Sahih Bukhari English local snapshot\n\nVerified build-local English rows from IslamHouse Sahih Bukhari, translator M. Muhsin Khan. Normal builds remain offline; ambiguous mappings are withheld.\n",encoding="utf-8")
    print(json.dumps(manifest,ensure_ascii=False,indent=2))

if __name__=="__main__": main()
