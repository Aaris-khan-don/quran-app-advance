#!/usr/bin/env python3
"""Acquire Arabic-verified English fallbacks for Musnad Ahmad and Sunan ad-Darimi.

Maintainer-only network acquisition. Normal Android/content builds MUST NOT call this script.

Source:
  gurgutan/sunnah_ar_en_dataset on Hugging Face, pinned by commit and LFS SHA-256.
The dataset card declares MIT and bilingual Arabic-English Hadith data.

Safety:
- Arabic and English must come from the same dataset row.
- Source Arabic must map strongly to exactly one pinned local Open-Hadith-Data core record.
- Number-only, semantic/AI, weak, split/merge and ambiguous collision mappings are rejected.
"""
from __future__ import annotations
import argparse, gzip, hashlib, io, json, re, shutil, sys, urllib.request
from collections import Counter, defaultdict
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from prepare_open_hadith_data import plain_records, source_paths
from hadeethenc_core_links import _best_collection_match, _build_core_index, match_identity, match_tokens

DATASET="gurgutan/sunnah_ar_en_dataset"
REVISION="a498ab95ef469a0573b7c8255882cfc90aeb5c3d"
DATA_URL=(
  "https://huggingface.co/datasets/"+DATASET+"/resolve/"+REVISION+
  "/sunnah_ar_en_dataset.jsonl.gz"
)
README_URL="https://huggingface.co/datasets/"+DATASET+"/raw/"+REVISION+"/README.md"
EXPECTED_DATA_SHA256="0f0fe24dde26c0f531cae220f5160865022cfd0d63acaf9a4166c6b55ef50a61"
EXPECTED_DATA_BYTES=16684525
CORE=ROOT/"source-vault"/"hadith"/"open-hadith-data"
OUT=ROOT/"source-vault"/"hadith"/"gurgutan-sunnah-ar-en"/"ahmad-darimi-en"
TARGETS={
  "Musnad Ahmad ibn Hanbal":"ahmad",
  "Sunan ad-Darimi":"darimi",
}

def sha(data:bytes)->str:
    return hashlib.sha256(data).hexdigest()

def fetch(url:str)->bytes:
    req=urllib.request.Request(url,headers={"User-Agent":"Aaris-Quran-SourceVault/1.0"})
    with urllib.request.urlopen(req,timeout=180) as r:
        data=r.read()
    if not data:
        raise ValueError("Empty download: "+url)
    return data

def load_core(collection:str)->dict[str,str]:
    inventory=json.loads((CORE/"SOURCE.json").read_text(encoding="utf-8"))
    meta=inventory["collections"][collection]
    return plain_records(source_paths(CORE,str(meta["local"])))

def clean(value)->str:
    return re.sub(r"\s+"," ",str(value or "")).strip()

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--output",type=Path,default=OUT)
    args=ap.parse_args()

    raw=fetch(DATA_URL)
    if len(raw)!=EXPECTED_DATA_BYTES or sha(raw)!=EXPECTED_DATA_SHA256:
        raise ValueError(
            f"Pinned dataset bytes changed: bytes={len(raw)} sha256={sha(raw)}"
        )
    readme=fetch(README_URL)
    readme_text=readme.decode("utf-8",errors="strict")
    lowered=readme_text.lower()
    if "license: mit" not in lowered or "musnad ahmad" not in lowered or "sunan ad-darimi" not in lowered:
        raise ValueError("Pinned dataset card no longer carries expected MIT/book evidence")

    source_rows={cid:[] for cid in TARGETS.values()}
    title_counts=Counter()
    id_title_counts=Counter()
    with gzip.GzipFile(fileobj=io.BytesIO(raw),mode="rb") as gz:
        for line_no,bline in enumerate(gz,1):
            if not bline.strip():
                continue
            row=json.loads(bline.decode("utf-8"))
            title=clean(row.get("book_title_en"))
            title_lower=title.lower()
            book_id_raw=row.get("book_id")
            try:
                book_id=int(book_id_raw)
            except (TypeError, ValueError):
                book_id=None
            title_counts[title]+=1
            id_title_counts[(str(book_id_raw),title)]+=1
            collection=None
            if book_id == 8 and title == "Musnad Ahmad ibn Hanbal":
                collection="ahmad"
            elif book_id == 9 and title == "Sunan al-Darimi":
                collection="darimi"
            if not collection:
                continue
            arabic=clean(row.get("hadith_text_ar"))
            english=clean(row.get("hadith_text_en"))
            if not arabic or not english:
                continue
            source_rows[collection].append({
                "arabic":arabic,
                "text":english,
                "hadith_uid":row.get("hadith_uid"),
                "hadith_book_id":row.get("hadith_book_id"),
                "hadith_chapter_id":row.get("hadith_chapter_id"),
                "chapter_name_en":clean(row.get("hadith_chapter_name_en")),
                "narrator_en":clean(row.get("hadith_narrator_en")),
            })

    if len(source_rows["ahmad"])<100 or len(source_rows["darimi"])<1000:
        raise ValueError(
            "Suspiciously low target rows: "
            +json.dumps({k:len(v) for k,v in source_rows.items()})
            +" actual_titles="+json.dumps(dict(title_counts),ensure_ascii=False)
            +" id_titles="+json.dumps(
                {f"{k[0]}|{k[1]}":v for k,v in id_title_counts.items()},
                ensure_ascii=False
            )
        )

    accepted=[]
    stats={}
    for collection in ("ahmad","darimi"):
        core=load_core(collection)
        index=_build_core_index(core)
        proposals=defaultdict(list)
        s=Counter({"dataset_rows":len(source_rows[collection])})
        for row in source_rows[collection]:
            m=_best_collection_match(row["arabic"],index)
            if m.get("status") not in {"exact","lexical"}:
                s["arabic_unmatched"]+=1
                continue
            number=str(m["number"])
            st=match_tokens(row["arabic"])
            ct=match_tokens(core[number])
            if len(st)<5 or len(ct)<5:
                s["too_short"]+=1
                continue
            ratio=min(len(st),len(ct))/max(len(st),len(ct))
            second=m.get("second")
            margin=float(m.get("margin") or 0.0)
            unique=second is None or margin>=0.055
            if m["status"]=="exact" and not unique:
                source_num=str(row.get("hadith_book_id") or "")
                exact_equal=match_identity(row["arabic"])==match_identity(core[number])
                if not (exact_equal and source_num==number):
                    s["ambiguous_exact"]+=1
                    continue
            if m["status"]=="lexical" and ratio<0.72:
                s["low_length_coverage"]+=1
                continue
            proposals[number].append({
                "collection":collection,
                "core_record_number":number,
                "language":"en",
                "text":row["text"],
                "source":"gurgutan/sunnah_ar_en_dataset",
                "source_revision":REVISION,
                "source_hadith_uid":row["hadith_uid"],
                "source_hadith_book_id":row["hadith_book_id"],
                "source_hadith_chapter_id":row["hadith_chapter_id"],
                "source_chapter_name_en":row["chapter_name_en"],
                "source_narrator_en":row["narrator_en"],
                "verification":{
                    "arabic_match_method":m["status"],
                    "arabic_match_metrics":m.get("best"),
                    "arabic_match_margin":margin,
                    "arabic_length_ratio":ratio,
                    "source_arabic_sha256":sha(match_identity(row["arabic"]).encode("utf-8")),
                    "core_arabic_sha256":sha(match_identity(core[number]).encode("utf-8")),
                    "translation_sha256":sha(row["text"].encode("utf-8")),
                },
            })
            s["arabic_matched"]+=1

        rows=[]
        for number,items in sorted(proposals.items(),key=lambda x:int(x[0])):
            unique={item["verification"]["translation_sha256"]:item for item in items}
            if len(unique)!=1:
                s["core_collision_quarantined"]+=1
                continue
            rows.append(next(iter(unique.values())))
        s["accepted_rows"]=len(rows)
        stats[collection]=dict(sorted(s.items()))
        accepted.extend(rows)

    if len([x for x in accepted if x["collection"]=="ahmad"])<100:
        raise ValueError("Too few verified Musnad Ahmad translations")
    if len([x for x in accepted if x["collection"]=="darimi"])<1000:
        raise ValueError("Too few verified Darimi translations")

    out=args.output.resolve()
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    translations=out/"translations.jsonl"
    translations.write_text(
        "".join(json.dumps(x,ensure_ascii=False,separators=(",",":"))+"\n" for x in accepted),
        encoding="utf-8"
    )
    (out/"DATASET_CARD.md").write_bytes(readme)
    manifest={
        "schema":1,
        "provider":DATASET,
        "provider_revision":REVISION,
        "captured_on":"2026-09-27",
        "languages":["ar","en"],
        "collections":{
            "ahmad":sum(1 for x in accepted if x["collection"]=="ahmad"),
            "darimi":sum(1 for x in accepted if x["collection"]=="darimi"),
        },
        "runtime_network_required":False,
        "normal_build_network_required":False,
        "source_url":DATA_URL,
        "source_file_sha256":EXPECTED_DATA_SHA256,
        "source_file_bytes":EXPECTED_DATA_BYTES,
        "dataset_card_sha256":sha(readme),
        "license_declaration":"MIT (dataset card)",
        "translation_record_count":len(accepted),
        "translations_sha256":sha(translations.read_bytes()),
        "stats":stats,
        "verification_policy":(
            "Arabic and English are retained from the same pinned dataset row. Source Arabic "
            "must map to one pinned local Open-Hadith-Data record by deterministic exact/lexical "
            "identity; lexical matches require >=72% source/core token-length ratio. Ambiguous "
            "exact matches require full normalized Arabic equality plus independent source/local "
            "record-number agreement. Number-only, semantic/AI, weak, split/merge and collisions "
            "are rejected."
        ),
    }
    (out/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    (out/"README.md").write_text(
        "# Ahmad/Darimi English local snapshot\n\n"
        "Pinned bilingual dataset rows from gurgutan/sunnah_ar_en_dataset, filtered to Musnad "
        "Ahmad and Sunan ad-Darimi and independently mapped to Aaris's local Arabic core. "
        "Normal builds never contact Hugging Face. See manifest.json and DATASET_CARD.md.\n",
        encoding="utf-8"
    )
    print(json.dumps(manifest,ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
