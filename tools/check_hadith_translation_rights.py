#!/usr/bin/env python3
"""Fail-closed admission check for distributable Hadith translation text."""
from __future__ import annotations
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
VAULT=ROOT/"source-vault/hadith"
POLICY=VAULT/"TRANSLATION_RIGHTS.json"


def fail(message: str):
    raise SystemExit("HADITH TRANSLATION RIGHTS FAILED: "+message)


def main():
    if not POLICY.is_file():
        fail("missing source-vault/hadith/TRANSLATION_RIGHTS.json")
    policy=json.loads(POLICY.read_text(encoding="utf-8"))
    if policy.get("schema")!=1:
        fail("unsupported translation-rights policy schema")
    if policy.get("policy")!="FULL_TRANSLATION_TEXT_REQUIRES_SOURCE_SPECIFIC_REDISTRIBUTION_RIGHTS":
        fail("translation-rights admission rule changed")

    admitted=policy.get("admitted_full_text_sources") or {}
    he=admitted.get("hadeethenc") or {}
    if he.get("status")!="ADMITTED" or set(he.get("languages") or [])!={"ar","en","ur","hi"}:
        fail("HadeethEnc English/Urdu/Hindi admission metadata is missing")
    for rel in he.get("evidence_files") or []:
        if not (ROOT/rel).is_file():
            fail("missing HadeethEnc rights evidence: "+rel)

    manifest=json.loads((VAULT/"hadeethenc/current/manifest.json").read_text(encoding="utf-8"))
    if manifest.get("provider")!="HadeethEnc.com" or manifest.get("runtime_network_required") is not False:
        fail("HadeethEnc snapshot identity/runtime policy changed")
    languages={str(x.get("language")) for x in manifest.get("languages") or []}
    if languages!={"ar","en","ur","hi"}:
        fail("reviewed HadeethEnc language set changed: "+",".join(sorted(languages)))

    # Known third-party full-collection dumps may be useful as metadata/research references, but
    # must never be checked into the distributable source vault without a separate rights grant.
    forbidden_fragments=("hadith-api-v1","sunnah-dump","sunnah-scrape")
    offenders=[]
    for path in VAULT.rglob("*"):
        rel=str(path.relative_to(VAULT)).lower()
        if path.is_file() and any(fragment in rel for fragment in forbidden_fragments):
            offenders.append(str(path.relative_to(ROOT)))
    if offenders:
        fail("unadmitted full-translation source bytes found: "+", ".join(sorted(offenders)))

    print("PASS: Hadith full-text translations are limited to source-specific admitted rights; HadeethEnc en/ur/hi remains the verified multilingual lane")


if __name__=="__main__":
    main()
