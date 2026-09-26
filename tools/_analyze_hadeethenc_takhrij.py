#!/usr/bin/env python3
"""Temporary/diagnostic report for HadeethEnc takhrij reference formats."""
from collections import Counter
from pathlib import Path
import json, re, sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from hadeethenc_xlsx import parse_workbook

wb=parse_workbook(ROOT/"source-vault/hadith/hadeethenc/current/ar.xlsx","ar")
records=wb["records"]
patterns=Counter()
samples={"bukhari":[],"muslim":[]}
for hid,row in records.items():
    t=str(row.get("takhrij") or "")
    low=t.lower()
    for key, needles in {
        "bukhari":("البخاري","bukhari"),
        "muslim":("مسلم","muslim"),
    }.items():
        if any(n in low for n in needles):
            if len(samples[key])<25:
                samples[key].append({"id":hid,"takhrij":t,"arabic":row.get("arabic","")[:180]})
            patterns[key]+=1
print(json.dumps({"counts":patterns,"samples":samples},ensure_ascii=False,indent=2))
