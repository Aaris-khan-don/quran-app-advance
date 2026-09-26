#!/usr/bin/env python3
"""Temporary diagnostic report for HadeethEnc source drift and takhrij."""
from collections import Counter
from pathlib import Path
import json, re, sys, unicodedata
from difflib import SequenceMatcher

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from hadeethenc_xlsx import parse_workbook, source_identity

parsed={}
for lang in ("ar","en","ur","hi"):
    parsed[lang]=parse_workbook(ROOT/f"source-vault/hadith/hadeethenc/current/{lang}.xlsx",lang)["records"]

def letters_only(value):
    value=unicodedata.normalize("NFC",str(value or ""))
    out=[]
    for ch in value:
        cat=unicodedata.category(ch)
        if cat.startswith("M") or cat.startswith("P") or cat.startswith("Z") or ch=="ـ":
            continue
        out.append(ch)
    return "".join(out)

drift={}
canonical=parsed["ar"]
for lang in ("en","ur","hi"):
    trans=parsed[lang]
    mismatches=[hid for hid in trans if source_identity(trans[hid]["arabic"]) != source_identity(canonical[hid]["arabic"])]
    mark_only=[]
    wording=[]
    ratios=[]
    samples=[]
    for hid in mismatches:
        a=letters_only(trans[hid]["arabic"]); b=letters_only(canonical[hid]["arabic"])
        if a==b:
            mark_only.append(hid)
        else:
            ratio=SequenceMatcher(None,a,b,autojunk=False).ratio()
            ratios.append(ratio)
            wording.append(hid)
            if len(samples)<12:
                samples.append({
                    "id":hid,"ratio":round(ratio,5),
                    "canonical":canonical[hid]["arabic"][:220],
                    "translated_workbook_arabic":trans[hid]["arabic"][:220],
                })
    drift[lang]={
        "translated_rows":len(trans),
        "raw_identity_mismatches":len(mismatches),
        "marks_punctuation_layout_only":len(mark_only),
        "remaining_wording_drift":len(wording),
        "remaining_ratio_min":round(min(ratios),5) if ratios else None,
        "remaining_ratio_median":round(sorted(ratios)[len(ratios)//2],5) if ratios else None,
        "samples":samples,
    }

patterns=Counter()
samples={"bukhari":[],"muslim":[]}
for hid,row in canonical.items():
    t=str(row.get("takhrij") or "")
    low=t.lower()
    for key, needles in {"bukhari":("البخاري","bukhari"),"muslim":("مسلم","muslim")}.items():
        if any(n in low for n in needles):
            patterns[key]+=1
            if len(samples[key])<8:
                samples[key].append({"id":hid,"takhrij":t})

print(json.dumps({"drift":drift,"takhrij_counts":patterns,"takhrij_samples":samples},ensure_ascii=False,indent=2))
