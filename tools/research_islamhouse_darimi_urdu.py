#!/usr/bin/env python3
from __future__ import annotations
import hashlib, json, re, subprocess, urllib.request
from pathlib import Path

URLS=[
 "https://d1.islamhouse.com/data/ur/ih_books/chain/ur_Sunan_Darmi/ur_01_Sunan_Darmi.pdf",
 "https://d1.islamhouse.com/data/ur/ih_books/chain/ur_Sunan_Darmi/ur_02_Sunan_Darmi.pdf",
]
OUT=Path("research/darimi-urdu")

def sha256(path):
    h=hashlib.sha256()
    with open(path,"rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""): h.update(chunk)
    return h.hexdigest()

def count_script(text):
    arabic=sum(1 for ch in text if "\u0600"<=ch<="\u06ff")
    urdu=sum(1 for ch in text if ch in "ٹڈڑںھہےگچژپک")
    return arabic,urdu

OUT.mkdir(parents=True,exist_ok=True)
report={"source_page":"https://islamhouse.com/ar/books/497035/","volumes":[]}
sample_lines=[]
for i,url in enumerate(URLS,1):
    pdf=OUT/f"vol{i}.pdf"
    txt=OUT/f"vol{i}.txt"
    req=urllib.request.Request(url,headers={"User-Agent":"Aaris-Quran-SourceVault/1.0"})
    with urllib.request.urlopen(req,timeout=180) as r:
        pdf.write_bytes(r.read())
    subprocess.run(["pdftotext","-layout",str(pdf),str(txt)],check=True)
    text=txt.read_text(encoding="utf-8",errors="replace")
    arabic,urdu=count_script(text)
    nonempty=[line.strip() for line in text.splitlines() if line.strip()]
    # IslamHouse PDFs expose RTL glyph order visually rather than logical Unicode order.
    # Reverse each extracted line deterministically; this restores readable Urdu/Arabic without OCR.
    repaired=[line[::-1].strip() for line in nonempty]
    numberish=[
        line for line in repaired
        if re.search(r"(?:حدیث|حديث|نمبر|رقم|\b(?:hadith|hadeeth)\b)",line,re.I)
        or re.search(r"[٠-٩۰-۹]{1,5}",line)
    ]
    mixed=[line for line in repaired if sum("\u0600"<=c<="\u06ff" for c in line)>=8]
    # Remove the repeated IslamHouse/online-library watermark and rank unique content lines.
    watermark="محکم دلائل و براہین سے مزین متنوع و منفرد موضوعات پر مشتمل مفت آن لائن مکتبہ"
    content_lines=[
        re.sub(r"[\u202a-\u202e\u2066-\u2069]", "", line).strip()
        for line in repaired
        if watermark not in line
    ]
    freq={}
    for line in content_lines:
        if len(line)>=4:
            freq[line]=freq.get(line,0)+1
    unique_ranked=sorted(freq, key=lambda line:(freq[line],-len(line),line))
    report["volumes"].append({
        "url":url,
        "bytes":pdf.stat().st_size,
        "sha256":sha256(pdf),
        "text_chars":len(text),
        "nonempty_lines":len(nonempty),
        "repaired_lines":len(repaired),
        "arabic_script_chars":arabic,
        "urdu_specific_chars":urdu,
        "numberish_line_count":len(numberish),
        "arabic_script_line_count":len(mixed),
        "content_line_count_without_watermark":len(content_lines),
        "unique_content_lines_without_watermark":len(freq),
    })
    sample_lines.append(f"=== VOLUME {i}: UNIQUE CONTENT LINES (watermark removed) ===")
    sample_lines.extend(unique_ranked[:220])
    sample_lines.append(f"=== VOLUME {i}: FIRST SCRIPT-RICH LINES ===")
    sample_lines.extend(mixed[:80])
    sample_lines.append(f"=== VOLUME {i}: FIRST NUMBERISH LINES ===")
    sample_lines.extend(numberish[:120])
    pdf.unlink()
    txt.unlink()

(OUT/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
(OUT/"samples.txt").write_text("\n".join(sample_lines[:900])+"\n",encoding="utf-8")
print(json.dumps(report,ensure_ascii=False,indent=2))
