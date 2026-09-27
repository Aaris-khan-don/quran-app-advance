#!/usr/bin/env python3
"""Run production Hadith reference predicates and Arabic normalization against local SQLite."""
import argparse
import base64
import json
import math
from pathlib import Path
import sqlite3
import subprocess
import tempfile
import time

from build_hadith import search_tokens

ROOT = Path(__file__).resolve().parents[1]


def enc(value):
    return base64.b64encode(value.encode()).decode()


def dec(value):
    return base64.b64decode(value).decode()


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--classes",type=Path,required=True)
    args=parser.parse_args()
    java=["java","-Xmx256m","-cp",str(args.classes),"com.aaris.quran.core.SearchIntentChecks"]
    subprocess.run(java,check=True)

    def lookup(db,query):
        plan=subprocess.check_output(java+["lookup",query],text=True).splitlines()
        return db.execute(
            "SELECT h.collection_id,h.record_number FROM hadith h WHERE "+dec(plan[0]),
            [dec(value) for value in plan[1:]]
        ).fetchall()

    fixture=sqlite3.connect(":memory:")
    fixture.executescript("""
      CREATE TABLE hadith(id TEXT,collection_id TEXT,record_number TEXT);
      CREATE TABLE hadith_reference(hadith_id TEXT,scheme TEXT,value TEXT);
      INSERT INTO hadith VALUES
       ('a','bukhari','556'),('b','muslim','556'),('c','muslim','556a'),
       ('d','muslim','556b'),('e','bukhari','5560'),('f','muslim','1');
      INSERT INTO hadith_reference VALUES ('f','source-ref','muslim:1');
    """)
    assert set(lookup(fixture,"5 5 6"))=={
        ("bukhari","556"),("muslim","556"),("muslim","556a"),("muslim","556b")
    }
    assert lookup(fixture,"सही बुखारी ५५६")==[("bukhari","556")]
    assert set(lookup(fixture,"صحيح مسلم ٥٥٦"))=={
        ("muslim","556"),("muslim","556a"),("muslim","556b")
    }
    assert lookup(fixture,"Muslim 556a")==[("muslim","556a")]
    assert lookup(fixture,"Sahih Muslim 5556")==[]
    fixture.close()

    path=ROOT/"app/src/main/assets/hadith.sqlite"
    if not path.is_file():
        print("Reference SQL fixture: PASS; no local corpus available")
        return

    db=sqlite3.connect(f"file:{path}?mode=ro",uri=True)
    manifest=json.loads(path.with_name("hadith-manifest.json").read_text())
    assert manifest["schema_version"]==3 and manifest["arabic_only"] is True
    assert manifest["language_coverage"]==["ar"]
    tables={row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert "editorial_translation" not in tables and "search_context" not in tables

    collections={row[0] for row in db.execute("SELECT id FROM collection")}
    core_nine={"bukhari","muslim","nasai","abudawud","tirmidhi","ibnmajah","malik","ahmad","darimi"}
    has_core_nine=core_nine<=collections
    if has_core_nine:
        generic_556=set(lookup(db,"556"))
        assert {(cid,"556") for cid in core_nine}<=generic_556
        for query in [
            "Bukhari 556","sahih bhukhari 556","bukahri556","सही बुखारी ५५६",
            "सही भुखारी ५५६","सहीह बुखारि ५५६","صحیح بخاری ۵۵۶",
            "صحيح البخري ٥٥٦","5 5 6 Sahih Bukhari"
        ]:
            assert lookup(db,query)==[("bukhari","556")]
        assert set(lookup(db,"sahih 556"))=={("bukhari","556"),("muslim","556")}
        assert {c for c,_ in lookup(db,"sahih")}=={"bukhari","muslim"}
        assert lookup(db,"Sahih Muslim 5556")==[]

    samples=[
        "إِنَّمَا الأَعْمَالُ بِالنِّيَّاتِ","انما الاعمال بالنيات",
        "ﻻ\u200f تَقْبَلُ","ﷺ","٥۵५","ه\u08f0ذا","إلٰهَ",
        "نص[123] آخر","اللّهُ\u200d","ی ک ى ٱ",
    ]
    samples += [row[0] for row in db.execute(
        "SELECT arabic FROM hadith WHERE record_number='1' ORDER BY collection_id"
    )]

    with tempfile.TemporaryDirectory(prefix="aaris-search-") as scratch:
        scratch=Path(scratch)
        source=scratch/"normalization.tsv"
        source.write_text("\n".join(enc(s) for s in samples)+"\n")
        actual=subprocess.check_output(java+["tokens",str(source)],text=True).splitlines()
        for sample,java_tokens in zip(samples,actual):
            assert search_tokens(sample)==set(dec(java_tokens).split()),("Normalization drift",sample)
        assert len(actual)==len(samples)

        def phrase(query):
            plan=subprocess.check_output(java+["phrase",query],text=True).splitlines()
            where,args_sql=dec(plan[0]),[dec(v) for v in plan[1:]]
            total=db.execute("SELECT count(*) FROM hadith h WHERE "+where,args_sql).fetchone()[0]
            rows=db.execute(
                "SELECT h.id,h.arabic FROM hadith h WHERE "+where+" ORDER BY h.id LIMIT 50",
                args_sql
            ).fetchall()
            assert len(rows)==min(50,total)
            return total,rows

        if has_core_nine:
            marked_query="حَدَّثَنَا قُتَيْبَةُ بْنُ سَعِيدٍ حَدَّثَنَا"
            plain_query="حدثنا قتيبة بن سعيد حدثنا"
            a,b=phrase(marked_query),phrase(plain_query)
            assert a==b and a[0]>=643,"Arabic phrase retrieval/normalization regressed"
            assert phrase("حدثنا")[0]>=57358,"Common Arabic words must support indexed pagination"
            assert phrase("Tirmidhi "+plain_query)[0]>0,"Scoped Arabic phrase lost"

            query="حدثنا قتيبه بن سعيد حدثنا"
            terms=sorted(search_tokens(query))
            data=scratch/"candidate-plan.tsv"
            lines=[enc(query)]
            for term in terms:
                df=db.execute("SELECT df FROM search_vocabulary WHERE token=?",(term,)).fetchone()
                weight=max(.25,math.log(1+manifest["records"]/(1+(df[0] if df else 0))))
                lines.append(enc(term)+"\t"+str(weight)+("\t"+enc("قتيبة") if term=="قتيبه" else ""))
            data.write_text("\n".join(lines)+"\n")
            plan=subprocess.check_output(java+["candidates",str(data)],text=True).splitlines()
            candidates=db.execute(
                "SELECT h.id FROM hadith h WHERE "+dec(plan[0]),
                [dec(v) for v in plan[1:]]
            ).fetchall()
            assert 0<len(candidates)<=1201
            assert any(hid.startswith("H:tirmidhi:") and hid.endswith(":0:1") for (hid,) in candidates)
            print(f"Arabic phrase: {a[0]} exact matches, 50 rows/page; typo candidates bounded at {len(candidates)}: PASS")

        row=db.execute(
            "SELECT id FROM hadith WHERE collection_id='bukhari' AND record_number='1'"
        ).fetchone()
        if row and has_core_nine:
            for query in ["إِنَّمَا الأَعْمَالُ بِالنِّيَّاتِ","انما الاعمال بالنيات"]:
                terms=sorted(search_tokens(query))
                marks=",".join("?" for _ in terms)
                started=time.monotonic()
                candidates=db.execute(
                    "SELECT h.id,h.arabic FROM hadith h WHERE h.collection_id='bukhari' AND h.rowid IN "
                    f"(SELECT hadith_rowid FROM search_token WHERE token IN ({marks}))",terms
                ).fetchall()
                source=scratch/"candidates.tsv"
                source.write_text(
                    enc(query)+"\t"+row[0]+"\n"+
                    "".join(hid+"\t"+enc(text)+"\n" for hid,text in candidates)
                )
                subprocess.run(java+["rank",str(source)],check=True)
                print(f"Indexed Arabic candidate + JVM check: {time.monotonic()-started:.3f}s")

        assert phrase("prophet ablution ritual")[0]==0,"English text leaked into Arabic-only FTS"

    db.close()
    print("Real Hadith pack: Arabic-only search, scoped references, suffixes and vocalized/plain Arabic: PASS")


if __name__=="__main__":
    main()
