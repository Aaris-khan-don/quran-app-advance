#!/usr/bin/env python3
"""Diagnose conservative Arabic identity bridges between Hadith editions."""
from __future__ import annotations
import argparse, json
from collections import Counter, defaultdict
from pathlib import Path

from hadith_api_translations import TranslationWitnesses, arabic_identity
from prepare_open_hadith_data import (
    plain_records, source_paths, verify_vocalized, vocalized_records
)

ROOT=Path(__file__).resolve().parents[1]
CORE=ROOT/"source-vault/hadith/open-hadith-data"


def token_windows(tokens,n=10):
    if len(tokens)<n:
        return []
    return [" ".join(tokens[i:i+n]) for i in range(len(tokens)-n+1)]


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--min-ratio",type=float,default=0.90)
    p.add_argument("--window",type=int,default=10)
    a=p.parse_args()
    inv=json.loads((CORE/"SOURCE.json").read_text())
    witnesses=TranslationWitnesses()
    report={}
    for cid in ("bukhari","muslim"):
        meta=inv["collections"][cid]
        baseline=plain_records(source_paths(CORE,meta["local"]))
        vocal=verify_vocalized(CORE,meta)
        core={n:arabic_identity(t) for n,t in vocalized_records(vocal,meta["vocalized"]["columns"],baseline)}
        src={n:arabic_identity(t) for n,t in witnesses.arabic[cid].items()}
        core_counts=Counter(core.values())
        src_counts=Counter(src.values())
        exact_core={k for k,v in core.items() if core_counts[v]==1 and src_counts[v]==1}

        shingle_index=defaultdict(set)
        for sn,text in src.items():
            toks=text.split()
            for w in token_windows(toks,a.window):
                shingle_index[w].add(sn)
        unique={w:next(iter(ids)) for w,ids in shingle_index.items() if len(ids)==1}

        candidate_by_core={}
        reverse=defaultdict(set)
        for cn,text in core.items():
            if cn in exact_core:
                continue
            ct=text.split()
            candidates=Counter()
            for w in token_windows(ct,a.window):
                sn=unique.get(w)
                if sn is not None:
                    candidates[sn]+=1
            accepted=[]
            for sn,hits in candidates.items():
                st=src[sn].split()
                short,long=(ct,st) if len(ct)<=len(st) else (st,ct)
                if not short:
                    continue
                ratio=len(short)/len(long)
                if ratio<a.min_ratio:
                    continue
                needle=" ".join(short)
                hay=" ".join(long)
                if needle not in hay:
                    continue
                accepted.append((sn,ratio,hits,len(ct),len(st)))
            if len(accepted)==1:
                candidate_by_core[cn]=accepted[0]
                reverse[accepted[0][0]].add(cn)

        one_to_one={
            cn:data for cn,data in candidate_by_core.items()
            if len(reverse[data[0]])==1
        }
        ratios=[x[1] for x in one_to_one.values()]
        report[cid]={
            "core_records":len(core),
            "source_records":len(src),
            "strict_unique_exact":len(exact_core),
            "conservative_containment_additional":len(one_to_one),
            "combined_possible":len(exact_core)+len(one_to_one),
            "min_ratio":min(ratios) if ratios else None,
            "avg_ratio":sum(ratios)/len(ratios) if ratios else None,
            "sample":dict(list(one_to_one.items())[:20]),
        }
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
