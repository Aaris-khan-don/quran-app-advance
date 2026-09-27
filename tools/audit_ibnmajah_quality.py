#!/usr/bin/env python3
"""Maintainer-only Sunan Ibn Majah English quality audit.

Build/runtime never depends on the network. This audit compares the final app-visible English
against a pinned Sunnah.com-derived benchmark (zafhi/hadith-database), keyed by normalized Arabic.
It also flags truncation/merge/readability defects independent of the benchmark.
"""
from __future__ import annotations
import argparse, json, re, sqlite3, urllib.request
from collections import defaultdict
from difflib import SequenceMatcher
from pathlib import Path

from hadeethenc_core_links import match_identity, match_tokens

BENCHMARK_COMMIT="ca32fd72aa16eeeb9a819c80bb65c9e78766532d"
BENCHMARK_URL=(
    "https://raw.githubusercontent.com/zafhi/hadith-database/"
    +BENCHMARK_COMMIT+"/db/by_book/the_9_books/ibnmajah.json"
)

def clean_en(value:str)->str:
    value=str(value or "").replace("’","'").replace("“",'"').replace("”",'"')
    value=re.sub(r"\s+"," ",value).strip().lower()
    value=re.sub(r"[^a-z0-9' ]+"," ",value)
    return " ".join(value.split())

def joined_english(row:dict)->str:
    en=row.get("english")
    if isinstance(en,dict):
        return " ".join(x.strip() for x in (str(en.get("narrator") or ""),str(en.get("text") or "")) if x.strip())
    return str(en or "").strip()

def final_rows(db:sqlite3.Connection):
    sql="""
    SELECT h.id,h.record_number,h.arabic,
      COALESCE((
        SELECT t.text FROM editorial_translation t
        WHERE t.hadith_id=h.id AND t.language='en' AND t.status IN ('released','reviewed')
        ORDER BY CASE t.status WHEN 'released' THEN 0 ELSE 1 END,t.rowid DESC LIMIT 1
      ),h.english) AS english,
      COALESCE((
        SELECT t.source_ref FROM editorial_translation t
        WHERE t.hadith_id=h.id AND t.language='en' AND t.status IN ('released','reviewed')
        ORDER BY CASE t.status WHEN 'released' THEN 0 ELSE 1 END,t.rowid DESC LIMIT 1
      ),h.source_ref) AS source_ref
    FROM hadith h WHERE h.collection_id='ibnmajah'
    ORDER BY CAST(h.record_number AS INTEGER),h.record_number
    """
    return db.execute(sql).fetchall()

def malformed(text:str)->list[str]:
    out=[]; t=str(text or "").strip()
    if len(t)<20: out.append("too-short")
    if re.search(r"\(as no\)\s*$|\bas no\)?\s*$",t,re.I): out.append("truncated-as-no")
    if re.search(r"\b(complies|decreases|qiblah|fire|qur'an|similar) It was narrated\b",t): out.append("joined-narrations-no-separator")
    if t.count("“")!=t.count("”"): out.append("curly-quote-imbalance")
    if t.count('"')%2: out.append("straight-quote-imbalance")
    if re.search(r"\bIt was narrated\b.*\bIt was narrated\b",t,re.S) and not re.search(r"[.!?][\"”']?\s+It was narrated",t):
        out.append("multi-narration-layout")
    if re.search(r"\b(None|null|undefined|N/A)\b",t,re.I): out.append("placeholder")
    return out

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--db",type=Path,default=Path("app/src/main/assets/hadith.sqlite"))
    ap.add_argument("--report",type=Path,default=Path("build/reports/ibnmajah-quality-audit.json"))
    args=ap.parse_args()

    req=urllib.request.Request(BENCHMARK_URL,headers={"User-Agent":"Aaris-Quran-IbnMajah-Audit/1.0"})
    with urllib.request.urlopen(req,timeout=120) as r:
        benchmark=json.load(r)
    hadiths=benchmark.get("hadiths") or []
    if len(hadiths)<4300:
        raise SystemExit(f"Benchmark unexpectedly small: {len(hadiths)}")

    by_identity=defaultdict(list)
    for row in hadiths:
        ar=str(row.get("arabic") or "").strip()
        en=joined_english(row)
        ident=match_identity(ar)
        if ident and en:
            by_identity[ident].append(en)

    db=sqlite3.connect(args.db)
    rows=final_rows(db)
    db.close()
    if len(rows)!=4332:
        raise SystemExit(f"Expected 4332 Ibn Majah rows, got {len(rows)}")

    issues=[]; exact=0; compared=0
    for hid,number,arabic,english,source_ref in rows:
        text=str(english or "").strip()
        source=str(source_ref or "")
        flags=malformed(text)
        ar_tokens=max(1,len(match_tokens(arabic)))
        en_tokens=len(clean_en(text).split())
        ratio=en_tokens/ar_tokens
        if ratio<0.18: flags.append("english-arabic-ratio-low")
        if ratio>5.0: flags.append("english-arabic-ratio-high")

        matches=by_identity.get(match_identity(arabic),[])
        sim=None
        if matches:
            exact+=1
            a=clean_en(text)
            sims=[SequenceMatcher(None,a,clean_en(b)).ratio() for b in matches if clean_en(b)]
            if sims:
                sim=max(sims); compared+=1
                # CTAN/Fawaz/Sunnah-derived wording should stay lexically close. Other translators
                # can legitimately differ, so only apply this gate to those source families.
                source_l=source.lower()
                if any(k in source_l for k in ("ctan","sunnah","fawaz","ibn majah completion")):
                    if sim<0.52: flags.append("low-similarity-to-sunnah-benchmark")
        if flags:
            issues.append({
                "record_number":str(number),"id":hid,"flags":sorted(set(flags)),
                "similarity":None if sim is None else round(sim,4),
                "ratio":round(ratio,3),"source_ref":source,
                "english":text[:900],
            })

    severity=lambda x:(0 if any(f in x["flags"] for f in (
        "truncated-as-no","joined-narrations-no-separator","placeholder","too-short")) else 1,
        x["similarity"] if x["similarity"] is not None else 1.0,
        int(re.sub(r"\D","",x["record_number"]) or 0))
    issues.sort(key=severity)
    report={
        "schema":1,"collection":"ibnmajah","records":len(rows),
        "benchmark_commit":BENCHMARK_COMMIT,"benchmark_records":len(hadiths),
        "exact_arabic_matches":exact,"lexically_compared":compared,
        "issue_count":len(issues),"issues":issues,
    }
    args.report.parent.mkdir(parents=True,exist_ok=True)
    args.report.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k!="issues"},ensure_ascii=False))
    print("TOP_ISSUES")
    for issue in issues[:80]:
        print(json.dumps(issue,ensure_ascii=False))
    if any(any(f in issue["flags"] for f in ("truncated-as-no","placeholder","too-short")) for issue in issues):
        raise SystemExit("Critical Ibn Majah English quality defects found")

if __name__=="__main__":
    main()
