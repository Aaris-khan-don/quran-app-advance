#!/usr/bin/env python3
"""Probe IslamHouse Bright Pearls DOCX structure for a safe one-time Hadith importer.

Maintainer-only network tool. It does not write source-vault content.
"""
from __future__ import annotations
import json, re, urllib.request, zipfile
from io import BytesIO
from xml.etree import ElementTree as ET

URL="https://d1.islamhouse.com/data/en/ih_books/single2/en-the-bright-pearls.docx"
NS="{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"

def fetch():
    req=urllib.request.Request(URL,headers={"User-Agent":"Aaris-Quran-SourceVault/1.0"})
    with urllib.request.urlopen(req,timeout=90) as r:
        data=r.read()
    if len(data)<10000:
        raise ValueError("Bright Pearls DOCX download is suspiciously small")
    return data

def paras(data):
    with zipfile.ZipFile(BytesIO(data)) as z:
        root=ET.fromstring(z.read("word/document.xml"))
    out=[]
    for p in root.iter(NS+"p"):
        text="".join(t.text or "" for t in p.iter(NS+"t"))
        text=re.sub(r"\s+"," ",text).strip()
        if text: out.append(text)
    return out

def main():
    ps=paras(fetch())
    refs=[]
    for i,p in enumerate(ps):
        if re.search(r"Abu\s+Daw|Aboo\s+Daaw|Tirmidh|at-Tirm|Al-Tirm",p,re.I):
            refs.append({
                "index":i,
                "text":p,
                "context":ps[max(0,i-3):min(len(ps),i+4)]
            })
    numbered=[p for p in ps if re.match(r"^(?:Hadith\s*)?#?\s*\d{1,4}\b",p,re.I)]
    print(json.dumps({
        "paragraphs":len(ps),
        "reference_hits":len(refs),
        "numbered_like":len(numbered),
        "first_40":ps[:40],
        "reference_samples":refs[:80],
        "numbered_samples":numbered[:80],
    },ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
