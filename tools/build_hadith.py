#!/usr/bin/env python3
"""Deterministic network-free builder for the Aaris Arabic-only Hadith pack."""
import argparse
import hashlib
import json
import re
import sqlite3
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "tools" / "hadith-catalog.json"
BUILDER_VERSION = "10"


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def require_string(obj, key):
    value = obj.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Missing/invalid {key}")
    return value.strip()


def normalize_arabic(value: str) -> str:
    value = unicodedata.normalize("NFC", value)
    value = (value.replace("ٱ", "ا").replace("أ", "ا").replace("إ", "ا").replace("آ", "ا")
                  .replace("ى", "ي").replace("ؤ", "و").replace("ئ", "ي").replace("ـ", ""))
    out = []
    for ch in value:
        if not unicodedata.category(ch).startswith("M"):
            out.append(ch)
    return re.sub(r"\s+", " ", "".join(out)).strip()


def search_text(value):
    value = re.sub(r'\[\d+\]', ' ', str(value or '')).replace("'", '').replace('’', '')
    value = unicodedata.normalize('NFKC', value).lower()
    for original, normalized in [('ٱ','ا'),('أ','ا'),('إ','ا'),('آ','ا'),('ى','ي'),('ی','ي'),('ک','ك')]:
        value=value.replace(original,normalized)
    chars=[]
    for ch in value:
        cp=ord(ch)
        if (0x610 <= cp <= 0x61a or 0x64b <= cp <= 0x65f or 0x6d6 <= cp <= 0x6ed
                or 0x8d3 <= cp <= 0x8ff or 0x898 <= cp <= 0x89f
                or cp in (0x670,0x640) or unicodedata.category(ch) == 'Cf'):
            continue
        if ch.isdecimal():
            ch=str(unicodedata.decimal(ch))
        chars.append(ch if ch.isalnum() else ' ')
    return ' '.join(''.join(chars).split())


def search_tokens(value):
    return set(search_text(value).split())


def build_search_index(db):
    for rowid,hadith_id,collection_id,record_number,arabic in db.execute(
            'SELECT rowid,id,collection_id,record_number,arabic FROM hadith'):
        normalized=search_text(arabic)
        db.execute(
            'INSERT INTO hadith_fts(hadith_id,collection_id,record_number,arabic) VALUES(?,?,?,?)',
            (hadith_id, collection_id, record_number, normalized)
        )
        terms=search_tokens(arabic)
        db.executemany('INSERT OR IGNORE INTO search_token VALUES(?,?)',
                       ((t,rowid) for t in sorted(terms)))
    db.execute('INSERT INTO search_vocabulary SELECT token,count(*) FROM search_token GROUP BY token')
    for (token,) in db.execute('SELECT token FROM search_vocabulary ORDER BY token'):
        value="^"+token+chr(36)
        grams=sorted({value[i:i+3] for i in range(max(0,len(value)-2))})
        db.executemany('INSERT OR IGNORE INTO search_gram VALUES(?,?)',((g,token) for g in grams))


def title_key(value):
    value = unicodedata.normalize("NFKD", str(value or "")).casefold()
    return "".join(ch for ch in value if ch.isalnum())


def safe_source_path(source_dir: Path, rel: str) -> Path:
    if not isinstance(rel, str) or not rel or rel.startswith("/") or ".." in Path(rel).parts:
        raise ValueError(f"Unsafe source path: {rel!r}")
    root=source_dir.resolve()
    path=(source_dir/rel).resolve()
    if path != root and root not in path.parents:
        raise ValueError(f"Source path escapes pack: {rel}")
    return path


def load_manifest(source_dir: Path):
    path=source_dir/"manifest.json"
    if not path.is_file():
        raise ValueError("Missing hadith manifest.json")
    manifest=json.loads(path.read_text(encoding="utf-8"))
    for key in ("pack_id","content_version","source_name","source_version","redistribution_basis"):
        require_string(manifest,key)
    if manifest.get("runtime_network_required") is True:
        raise ValueError("Offline Hadith pack may not require runtime network access")
    if manifest.get("language_coverage") != ["ar"]:
        raise ValueError("Hadith pack must be Arabic-only")

    files=manifest.get("files")
    if not isinstance(files,dict) or not files:
        raise ValueError("Manifest must declare source files and SHA-256 hashes")
    license_files=manifest.get("license_files")
    if not isinstance(license_files,list) or not license_files:
        raise ValueError("At least one license/permission file must be declared")
    for rel in license_files:
        if rel not in files:
            raise ValueError(f"License file not hash-locked: {rel}")
    for rel,expected in files.items():
        if not isinstance(expected,str) or not re.fullmatch(r"[0-9a-f]{64}",expected):
            raise ValueError(f"Invalid source declaration: {rel!r}")
        p=safe_source_path(source_dir,rel)
        if not p.is_file() or digest(p)!=expected:
            raise ValueError(f"Source hash mismatch: {rel}")
    undeclared={
        str(p.relative_to(source_dir)) for p in source_dir.rglob("*.jsonl")
        if str(p.relative_to(source_dir)) not in files
    }
    if undeclared:
        raise ValueError("Undeclared JSONL source files: "+", ".join(sorted(undeclared)))
    return manifest


def open_db(path: Path):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(path.suffix+".tmp")
    tmp.unlink(missing_ok=True)
    db=sqlite3.connect(tmp)
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript("""
    PRAGMA page_size=4096;
    PRAGMA user_version=3;

    CREATE TABLE collection(
      id TEXT PRIMARY KEY,
      group_name TEXT NOT NULL,
      name_en TEXT NOT NULL,
      name_ar TEXT NOT NULL,
      kind TEXT NOT NULL,
      edition TEXT NOT NULL,
      source_name TEXT NOT NULL,
      source_version TEXT NOT NULL
    );
    CREATE TABLE book(
      id TEXT PRIMARY KEY,
      collection_id TEXT NOT NULL,
      number TEXT NOT NULL,
      name_en TEXT,
      name_ar TEXT,
      UNIQUE(collection_id,number),
      FOREIGN KEY(collection_id) REFERENCES collection(id)
    );
    CREATE TABLE chapter(
      id TEXT PRIMARY KEY,
      collection_id TEXT NOT NULL,
      book_id TEXT,
      number TEXT NOT NULL,
      name_en TEXT,
      name_ar TEXT,
      FOREIGN KEY(collection_id) REFERENCES collection(id),
      FOREIGN KEY(book_id) REFERENCES book(id)
    );
    CREATE TABLE hadith(
      id TEXT PRIMARY KEY,
      collection_id TEXT NOT NULL,
      book_id TEXT,
      chapter_id TEXT,
      record_number TEXT NOT NULL,
      record_kind TEXT NOT NULL,
      arabic TEXT NOT NULL,
      source_ref TEXT NOT NULL,
      source_sha256 TEXT NOT NULL,
      search_ar TEXT NOT NULL,
      FOREIGN KEY(collection_id) REFERENCES collection(id),
      FOREIGN KEY(book_id) REFERENCES book(id),
      FOREIGN KEY(chapter_id) REFERENCES chapter(id)
    );
    CREATE VIRTUAL TABLE hadith_fts USING fts4(
      hadith_id,collection_id,record_number,arabic,tokenize=unicode61
    );
    CREATE TABLE hadith_reference(
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      hadith_id TEXT NOT NULL,
      scheme TEXT NOT NULL,
      value TEXT NOT NULL,
      UNIQUE(hadith_id,scheme,value),
      FOREIGN KEY(hadith_id) REFERENCES hadith(id)
    );
    CREATE TABLE grade_assertion(
      id TEXT PRIMARY KEY,
      hadith_id TEXT NOT NULL,
      grade TEXT NOT NULL,
      grader TEXT NOT NULL,
      source_version TEXT NOT NULL,
      FOREIGN KEY(hadith_id) REFERENCES hadith(id)
    );
    CREATE TABLE search_token(
      token TEXT NOT NULL,hadith_rowid INTEGER NOT NULL,
      PRIMARY KEY(token,hadith_rowid)
    ) WITHOUT ROWID;
    CREATE TABLE search_vocabulary(token TEXT PRIMARY KEY,df INTEGER NOT NULL) WITHOUT ROWID;
    CREATE TABLE search_gram(
      gram TEXT NOT NULL,token TEXT NOT NULL,PRIMARY KEY(gram,token)
    ) WITHOUT ROWID;
    CREATE TABLE provenance(key TEXT PRIMARY KEY,value TEXT NOT NULL);

    CREATE INDEX hadith_by_collection ON hadith(collection_id,record_number);
    CREATE INDEX hadith_by_number ON hadith(record_number);
    CREATE INDEX hadith_by_book ON hadith(book_id,record_number);
    CREATE INDEX hadith_by_chapter ON hadith(chapter_id,record_number);
    CREATE INDEX hadith_reference_lookup ON hadith_reference(scheme,value);
    CREATE INDEX hadith_reference_value ON hadith_reference(value,hadith_id);
    CREATE INDEX grade_assertion_lookup ON grade_assertion(hadith_id,id);
    """)
    return db,tmp


def canonical_text_hash(arabic: str) -> str:
    return hashlib.sha256(arabic.encode("utf-8")).hexdigest()


def insert_collection(db,row,manifest):
    db.execute("INSERT INTO collection VALUES(?,?,?,?,?,?,?,?)",(
        require_string(row,"id"),require_string(row,"group"),require_string(row,"name_en"),
        require_string(row,"name_ar"),str(row.get("kind") or "hadith"),
        require_string(row,"edition"),manifest["source_name"],manifest["source_version"]
    ))


def insert_hadith(db,row,seen):
    forbidden={
        "english","urdu","bangla","narrator_en","isnad_en","matn_en",
        "editorial_translations","search_contexts"
    }
    present=sorted(k for k in forbidden if k in row and row.get(k) not in (None,"",[],{}))
    if present:
        raise ValueError("Arabic-only Hadith row contains translated payload: "+", ".join(present))

    hid=require_string(row,"id")
    if hid in seen:
        raise ValueError(f"Duplicate hadith id {hid}")
    seen.add(hid)
    arabic=require_string(row,"arabic")
    declared=row.get("source_sha256")
    actual=canonical_text_hash(arabic)
    if declared is not None and declared!=actual:
        raise ValueError(f"Arabic text hash mismatch for {hid}")
    db.execute("INSERT INTO hadith VALUES(?,?,?,?,?,?,?,?,?,?)",(
        hid,require_string(row,"collection_id"),row.get("book_id"),row.get("chapter_id"),
        require_string(row,"record_number"),str(row.get("record_kind") or "hadith"),
        arabic,require_string(row,"source_ref"),actual,normalize_arabic(arabic)
    ))
    for ref in row.get("references",[]):
        db.execute("INSERT INTO hadith_reference(hadith_id,scheme,value) VALUES(?,?,?)",
                   (hid,require_string(ref,"scheme"),require_string(ref,"value")))
    for grade in row.get("grades",[]):
        db.execute("INSERT INTO grade_assertion VALUES(?,?,?,?,?)",(
            require_string(grade,"id"),hid,require_string(grade,"grade"),
            require_string(grade,"grader"),require_string(grade,"source_version")
        ))


def import_jsonl(db,source_dir:Path,manifest):
    seen=set()
    counters={"collection":0,"book":0,"chapter":0,"hadith":0}
    for rel in manifest["files"]:
        if not rel.endswith(".jsonl"):
            continue
        path=safe_source_path(source_dir,rel)
        with path.open(encoding="utf-8") as f:
            for line_no,raw in enumerate(f,1):
                if not raw.strip():
                    continue
                try:
                    row=json.loads(raw)
                    kind=row.get("type","hadith")
                    if kind=="collection":
                        insert_collection(db,row,manifest);counters["collection"]+=1
                    elif kind=="book":
                        db.execute("INSERT INTO book VALUES(?,?,?,?,?)",(
                            require_string(row,"id"),require_string(row,"collection_id"),
                            require_string(row,"number"),row.get("name_en"),row.get("name_ar")
                        ));counters["book"]+=1
                    elif kind=="chapter":
                        db.execute("INSERT INTO chapter VALUES(?,?,?,?,?,?)",(
                            require_string(row,"id"),require_string(row,"collection_id"),
                            row.get("book_id"),require_string(row,"number"),
                            row.get("name_en"),row.get("name_ar")
                        ));counters["chapter"]+=1
                    elif kind=="hadith":
                        insert_hadith(db,row,seen);counters["hadith"]+=1
                    else:
                        raise ValueError(f"Unknown record type {kind}")
                except Exception as e:
                    raise ValueError(f"{rel}:{line_no}: {e}") from e

    if counters["collection"]==0 or counters["hadith"]==0:
        raise ValueError("Hadith pack is empty")
    required=manifest.get("required_collection_ids")
    if required is not None:
        actual={row[0] for row in db.execute("SELECT id FROM collection")}
        missing=sorted(set(required)-actual)
        extra=sorted(actual-set(required))
        if missing or (manifest.get("exact_collection_set",False) and extra):
            raise ValueError(f"Collection coverage mismatch; missing={missing}, extra={extra}")
    return counters


def build(source_dir:Path,output:Path):
    manifest=load_manifest(source_dir)
    db,tmp=open_db(output)
    try:
        counters=import_jsonl(db,source_dir,manifest)
        build_search_index(db)
        marked=sum(bool(re.search(r"[\u064b-\u0652\u0670]",text))
                   for (text,) in db.execute("SELECT arabic FROM hadith"))
        required_mark_collections=manifest.get("require_vowel_marks_collection_ids",[])
        for collection_id in required_mark_collections:
            total=db.execute("SELECT count(*) FROM hadith WHERE collection_id=?",(collection_id,)).fetchone()[0]
            vocalized=sum(bool(re.search(r"[\u064b-\u0652\u0670]",text))
                          for (text,) in db.execute(
                              "SELECT arabic FROM hadith WHERE collection_id=?",(collection_id,)))
            if total<1 or vocalized!=total:
                raise ValueError(f"{collection_id}: required source vowel marks are incomplete")

        provenance={
            "pack_id":manifest["pack_id"],"content_version":manifest["content_version"],
            "source_name":manifest["source_name"],"source_version":manifest["source_version"],
            "redistribution_basis":manifest["redistribution_basis"],
            "builder_version":BUILDER_VERSION,"record_count":str(counters["hadith"]),
            "language_coverage":"ar",
        }
        db.executemany("INSERT INTO provenance VALUES(?,?)",provenance.items())
        db.commit()
        if db.execute("PRAGMA integrity_check").fetchone()[0]!="ok":
            raise ValueError("SQLite integrity check failed")
        broken=db.execute("PRAGMA foreign_key_check").fetchall()
        if broken:
            raise ValueError(f"Broken foreign keys: {broken[:5]}")
        if db.execute("SELECT count(*) FROM sqlite_master WHERE name IN ('editorial_translation','search_context')").fetchone()[0]:
            raise ValueError("Translation tables must not exist in Arabic-only pack")
        db.execute("VACUUM")
        db.close()
        tmp.replace(output)

        generated={
            "schema_version":3,
            "pack_id":manifest["pack_id"],
            "content_version":manifest["content_version"],
            "source_name":manifest["source_name"],
            "source_version":manifest["source_version"],
            "redistribution_basis":manifest["redistribution_basis"],
            "builder_version":BUILDER_VERSION,
            "sqlite_sha256":digest(output),
            "sqlite_bytes":output.stat().st_size,
            "collections":counters["collection"],
            "books":counters["book"],
            "chapters":counters["chapter"],
            "records":counters["hadith"],
            "language_coverage":["ar"],
            "arabic_only":True,
            "arabic_records_with_vowel_marks":marked,
            "vocalization_note":"Presence of some marks does not establish complete or reviewed vocalization.",
            "vocalization":manifest.get("vocalization"),
            "vocalized_required_collection_ids":required_mark_collections,
            "normal_build_network_required":manifest.get("normal_build_network_required",False),
            "source_files":{rel:digest(safe_source_path(source_dir,rel)) for rel in manifest["files"]},
            "license_files":list(manifest["license_files"]),
            "runtime_network_required":False,
        }
        (output.parent/"hadith-manifest.json").write_text(
            json.dumps(generated,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        print(json.dumps(generated,ensure_ascii=False,indent=2))
    except Exception:
        try: db.close()
        except Exception: pass
        tmp.unlink(missing_ok=True)
        raise


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--source",required=True,type=Path)
    parser.add_argument("--output",default=Path("app/src/main/assets/hadith.sqlite"),type=Path)
    args=parser.parse_args()
    build(args.source.resolve(),args.output.resolve())


if __name__=="__main__":
    main()
