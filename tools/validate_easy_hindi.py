#!/usr/bin/env python3
"""Check authored easy-Hindi coverage and real Arabic–Hindi links, entirely offline.

Structural validation is not a scholarly or line-by-line semantic approval. Use the
explicit development flags only while authoring; release checks must use neither.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COUNTS = {1:7, 2:286, 3:200, 4:176, 5:120, 6:165, 7:206, 8:75, 9:129, 10:109,
          11:123, 12:111, 13:43, 14:52, 15:99, 16:128, 17:111, 18:110, 19:98, 20:135,
          21:112, 22:78, 23:118, 24:64, 25:77, 26:227, 27:93, 28:88, 29:69, 30:60,
          31:34, 32:30, 33:73, 34:54, 35:45, 36:83, 37:182, 38:88, 39:75, 40:85,
          41:54, 42:53, 43:89, 44:59, 45:37, 46:35, 47:38, 48:29, 49:18, 50:45,
          51:60, 52:49, 53:62, 54:55, 55:78, 56:96, 57:29, 58:22, 59:24, 60:13,
          61:14, 62:11, 63:11, 64:18, 65:12, 66:12, 67:30, 68:52, 69:52, 70:44,
          71:28, 72:28, 73:20, 74:56, 75:40, 76:31, 77:50, 78:40, 79:46, 80:42,
          81:29, 82:19, 83:36, 84:25, 85:22, 86:17, 87:19, 88:26, 89:30, 90:20,
          91:15, 92:21, 93:11, 94:8, 95:8, 96:19, 97:5, 98:8, 99:8, 100:11,
          101:11, 102:8, 103:3, 104:9, 105:5, 106:4, 107:7, 108:3, 109:6, 110:3,
          111:5, 112:4, 113:5, 114:6}
SURAHS = tuple(COUNTS)
AUTHORED_SURAHS = tuple(surah for surah in SURAHS if surah != 1)
AYAH_COUNT = sum(COUNTS.values())
AUTHORED_AYAH_COUNT = AYAH_COUNT - COUNTS[1]
BANNED = ('तथा','यद्यपि','तनिक','किंतु','परंतु','कदापि','अत्यंत','सचेत','निश्चय ही',
          'पश्चात','क्षमा','दयालु','संदेह','परोक्ष निंदा','संबंधी','अग्नि','गगन','ग्रंथ')
HEAVY = re.compile(r'(?<![\w\u0900-\u097f])(?:'+'|'.join(map(re.escape,BANNED))+r')(?![\w\u0900-\u097f])')
COLOR = re.compile(r'#[0-9A-Fa-f]{6}')
REVIEW_MARKER = re.compile(r'\{\s*\d+(?:\s*[-+,]\s*\d+)*\s*\}')

class InvalidContent(ValueError):
    pass

def require(condition, where, message):
    if not condition:
        raise InvalidContent(f'{where}: {message}')

def text(value, where, *, empty=False):
    require(isinstance(value,str),where,'expected text')
    require(empty or bool(value.strip()),where,'empty text')
    require(not any(c in value for c in '()[]'),where,'brackets or footnote markers in reading text')
    require(REVIEW_MARKER.search(value) is None,where,'unresolved reviewer word-link marker in reading text')
    require('MISSING' not in value and '\ufffd' not in value,where,'missing-source placeholder or broken Unicode')
    match=HEAVY.search(value)
    require(match is None,where,'heavy word: '+(match.group() if match else ''))
    return value

def canonical_words(root=ROOT):
    result={}
    for line in (root/'source-vault/tanzil/quran-uthmani.txt').read_text().splitlines():
        if not re.match(r'^\d+\|\d+\|',line):
            continue
        s,a,arabic=line.split('|',2);s,a=int(s),int(a)
        if s not in COUNTS:
            continue
        words=[m.group() for m in re.finditer(r'\S+',arabic)
               if any('\u0621'<=c<='\u064a' or c=='ٱ' for c in m.group())]
        if a==1 and s not in (1,9):
            words=words[4:]
        result[f'{s}:{a}']=words
    for s,count in COUNTS.items():
        require(sum(ref.startswith(f'{s}:') for ref in result)==count,'canonical','surah coordinate count differs')
    return result

def read_rows(path):
    data=json.loads(path.read_text())
    if isinstance(data,list):
        return data
    require(isinstance(data,dict),str(path),'expected JSON object or array')
    if 'ref' in data:
        return [data]
    for key in ('ayahs','verses','rows'):
        if key in data:
            value=data[key]
            if isinstance(value,list):
                return value
            if isinstance(value,dict):
                return list(value.values())
    raise InvalidContent(f'{path}: missing ayah array')

def check_compact(clause, start, end, where):
    links=clause.get('links');targets=clause.get('hindi')
    require(isinstance(links,list) and bool(links),where,'missing source links')
    require(isinstance(targets,list) and bool(targets),where,'missing Hindi link spans')
    by={};next_word=start
    for i,link in enumerate(links):
        at=f'{where}.links[{i}]'
        require(isinstance(link,list) and len(link) in (3,4),at,'expected [start,end,gloss,optionalNote]')
        first,last=link[:2]
        require(type(first) is int and type(last) is int,at,'word positions must be integers')
        require(first==next_word and first<=last<=end,at,'gap, overlap or out-of-range source group')
        text(link[2],at+'.gloss')
        if len(link)==4:
            text(link[3],at+'.note')
        by[first]=link;next_word=last+1
    require(next_word==end+1,where,'source links omit final word(s)')
    referenced=set();hindi=[]
    for i,target in enumerate(targets):
        at=f'{where}.hindi[{i}]'
        require(isinstance(target,list) and len(target) in (2,3),at,
                'expected [sourceGroupStart,text,optionalSharedStarts]')
        first,fragment=target[:2]
        require(type(first) is int and (first==0 or first in by),at,'unknown or cross-clause link')
        text(fragment,at,empty=True)
        require(fragment!='',at,'empty Hindi span')
        hindi.append(fragment)
        if first:
            require(bool(fragment.strip()),at,'linked whitespace has no meaning')
            referenced.add(first)
        if len(target)==3:
            shared=target[2]
            require(first!=0 and isinstance(shared,list) and bool(shared),at,'invalid shared Hindi span')
            require(all(type(owner) is int and owner in by for owner in shared),at,
                    'unknown or cross-clause shared owner')
            require(first not in shared and len(shared)==len(set(shared)),at,'duplicate shared Hindi owner')
            referenced.update(shared)
    require(referenced==set(by),where,'source group has no linked Hindi meaning')
    require(''.join(hindi)==clause['clauseHindi'],where,'Hindi spans do not reconstruct clauseHindi exactly')
    return len(links)

def check_expanded(clause, canonical, start, end, where):
    tokens=clause.get('arTokens');targets=clause.get('hiTokens')
    require(isinstance(tokens,list) and len(tokens)==end-start+1,where,'arTokens count differs from canonical clause words')
    require(isinstance(targets,list) and bool(targets),where,'missing hiTokens')
    by={};groups={}
    for position,token in zip(range(start,end+1),tokens):
        at=f'{where}.arTokens[{position}]'
        require(isinstance(token,dict),at,'expected Arabic token object')
        identity=token.get('id')
        require(isinstance(identity,str) and identity and identity not in by,at,'missing/duplicate Arabic token ID')
        require(token.get('text')==canonical[position-1],at,'Arabic token differs from immutable canonical source')
        for key in ('baseMeaning','contextMeaning','teacherNote'):
            text(token.get(key),at+'.'+key)
        if 'baseMeaningScope' in token:
            require(token['baseMeaningScope'] in ('word','aligned_phrase'),at,'invalid base meaning scope')
            require(token.get('baseMeaningSource') in ('editorial','lexicon','local_context','aligned_phrase'),
                    at,'missing base meaning source')
            if token['baseMeaningScope']=='aligned_phrase':
                require(token.get('groupId') and token.get('groupMeaning')==token['baseMeaning']
                        and token['baseMeaningSource']=='aligned_phrase',at,'unqualified phrase base meaning')
        require(isinstance(token.get('color'),str) and bool(COLOR.fullmatch(token['color'])),at,'invalid color')
        by[identity]=token
        group=token.get('groupId',identity)
        groups.setdefault(group,[]).append(token)
    used=set();fragments=[]
    for i,target in enumerate(targets):
        at=f'{where}.hiTokens[{i}]'
        require(isinstance(target,dict),at,'expected Hindi token object')
        fragment=text(target.get('text'),at+'.text',empty=True)
        require(fragment!='',at,'empty Hindi span')
        fragments.append(fragment)
        link=target.get('linkId')
        # Null/0 are allowed only for explicitly unaligned grammar and punctuation.
        if link in (None,0,''):
            require(not target.get('wordIds'),at,'unaligned span contains source word IDs')
            require('sharedLinkIds' not in target and 'sharedWordIds' not in target,at,
                    'unaligned span contains shared owners')
            continue
        linked=groups.get(link) or ([by[link]] if link in by else None)
        require(linked is not None,at,'unknown or cross-clause linkId')
        word_ids=target.get('wordIds')
        if word_ids is not None:
            require(isinstance(word_ids,list) and set(word_ids)=={t['id'] for t in linked},at,'wordIds do not match source group')
        require(all(target.get('color')==t['color'] for t in linked),at,'Arabic/Hindi link colors differ')
        used.update(t['id'] for t in linked)
        if 'sharedLinkIds' in target or 'sharedWordIds' in target:
            shared=target.get('sharedLinkIds')
            require(isinstance(shared,list) and bool(shared),at,'missing shared link IDs')
            require(all(isinstance(owner,str) and owner in groups for owner in shared),at,
                    'unknown or cross-clause shared link ID')
            require(link not in shared and len(shared)==len(set(shared)),at,'duplicate shared Hindi owner')
            shared_words=[token['id'] for owner in shared for token in groups[owner]]
            require(target.get('sharedWordIds')==shared_words,at,'shared word IDs do not match source groups')
            used.update(shared_words)
    require(used==set(by),where,'Arabic tokens without linked Hindi spans')
    require(''.join(fragments)==clause['clauseHindi'],where,'hiTokens do not reconstruct clauseHindi exactly')
    return len(groups)

def check_row(row, canonical, *, allow_pending=False):
    require(isinstance(row,dict),'row','expected object')
    ref=row.get('ref');require(ref in canonical,str(ref),'unknown Quran coordinate')
    full=text(row.get('fullAyahEasy'),ref+'.fullAyahEasy')
    text(row.get('teacherSummary'),ref+'.teacherSummary')
    clauses=row.get('clauses');require(isinstance(clauses,list) and bool(clauses),ref,'missing clauses')
    next_word=1;pending=0;groups=0;ids=set()
    for index,clause in enumerate(clauses):
        at=f'{ref}.clauses[{index}]'
        require(isinstance(clause,dict),at,'expected clause object')
        start,end=clause.get('startWord'),clause.get('endWord')
        require(type(start) is int and type(end) is int,at,'missing integer canonical word range')
        require(start==next_word and start<=end<=len(canonical[ref]),at,'source clause gap/overlap/out-of-range')
        next_word=end+1
        line=text(clause.get('clauseHindi'),at+'.clauseHindi')
        if 'note' in clause:
            text(clause['note'],at+'.note',empty=allow_pending)
        connector=clause.get('connector')
        if connector is not None:
            text(connector,at+'.connector')
            require(line.lstrip('“"').startswith(connector),at,'connector is not at clause beginning')
        if 'links' in clause or 'hindi' in clause:
            groups+=check_compact(clause,start,end,at)
        elif 'arTokens' in clause or 'hiTokens' in clause:
            groups+=check_expanded(clause,canonical[ref],start,end,at)
            for token in clause['arTokens']:
                require(token['id'] not in ids,at,'duplicate token ID across clauses')
                ids.add(token['id'])
        else:
            require(allow_pending,at,'alignment not authored')
            pending+=1
    require(next_word==len(canonical[ref])+1,ref,'clauses omit canonical final word(s)')
    require(' '.join(c['clauseHindi'] for c in clauses)==full,ref,'clauses do not reconstruct fullAyahEasy exactly')
    return {'clauses':len(clauses),'groups':groups,'pendingClauses':pending}

def check_runtime_pack(root=ROOT):
    """Verify the exact shipped bytes, full export and canonical coordinates together."""
    assets=root/'app/src/main/assets'
    folder=assets/'easy-hindi'
    export=root/'data/easy-hindi'
    canonical=canonical_words(root)
    manifest_bytes=(folder/'manifest.json').read_bytes()
    manifest=json.loads(manifest_bytes)
    require((export/'manifest.json').read_bytes()==manifest_bytes,'manifest','runtime/export manifests differ')
    require(manifest.get('editionId')=='aaris_easy_hindi' and manifest.get('schema')==1,
            'manifest','unexpected edition or schema')
    require(manifest.get('ayahCount')==AYAH_COUNT and manifest.get('newAyahCount')==AUTHORED_AYAH_COUNT,
            'manifest','incomplete ayah counts')
    require(manifest.get('surahRange')==[SURAHS[0],SURAHS[-1]],'manifest','unexpected surah range')
    require(hashlib.sha256((assets/'fatiha-hindi.json').read_bytes()).hexdigest()==manifest.get('fatihaSha256'),
            'Fatiha','accepted runtime asset hash differs')
    require(hashlib.sha256((export/'001.json').read_bytes()).hexdigest()==manifest.get('fatihaExportSha256'),
            'Fatiha','export hash differs')
    entries=manifest.get('surahs',[])
    require([entry.get('surah') for entry in entries]==list(AUTHORED_SURAHS),
            'manifest','surah sequence is incomplete')
    totals=Counter()
    fatiha=json.loads((assets/'fatiha-hindi.json').read_text())['verses']
    for surah in SURAHS:
        expanded=read_rows(export/f'{surah:03d}.json')
        expected=[f'{surah}:{a}' for a in range(1,COUNTS[surah]+1)]
        require([r.get('ref') for r in expanded]==expected,str(surah),'export coordinates differ')
        if surah>1:
            entry=entries[surah-2]
            raw=(folder/f'{surah:03d}.json').read_bytes()
            require(hashlib.sha256(raw).hexdigest()==entry.get('sha256'),str(surah),'runtime hash differs')
            authored=root/'source-vault/easy-hindi'/f'surah-{surah:03d}.json'
            require(hashlib.sha256(authored.read_bytes()).hexdigest()==entry.get('sourceSha256'),
                    str(surah),'runtime pack is stale relative to authored text')
            authored_rows={row['ref']:row for row in read_rows(authored)}
            runtime=json.loads(raw)
            require(runtime.get('format')==2 and runtime.get('surah')==surah,str(surah),'runtime identity differs')
            rows=runtime['verses']
            require(set(rows)=={str(a) for a in range(1,COUNTS[surah]+1)},str(surah),'runtime coordinates differ')
            require(entry.get('ayahCount')==COUNTS[surah],str(surah),'manifest ayah count differs')
        groups=words=0
        for item in expanded:
            ref=item['ref'];number=ref.split(':')[1]
            stats=check_row(item,canonical)
            for clause in item['clauses']:
                for token in clause['arTokens']:
                    require('baseMeaningScope' in token and 'baseMeaningSource' in token,
                            ref,'export base meaning lacks scope/source')
            totals.update(stats);totals['ayahs']+=1
            groups+=stats['groups'];words+=len(canonical[ref])
            if surah==1:
                paragraph=' '.join(''.join(segment[1] for segment in c['hindi']) for c in fatiha[number])
                require(paragraph==item['fullAyahEasy'],ref,'Fatiha paragraph changed')
                require(len(fatiha[number])==len(item['clauses']),ref,'Fatiha clause count differs')
                for source_clause, expanded_clause in zip(fatiha[number], item['clauses']):
                    tokens={token['id']:token for token in expanded_clause['arTokens']}
                    for link in source_clause['links']:
                        first,last,gloss=link[:3]
                        for position in range(first,last+1):
                            custom=source_clause.get('wordMeanings',{}).get(str(position),{})
                            token=tokens[f'w{position}']
                            require(token['baseMeaning']==custom.get('baseMeaning',link[4] if len(link)>4 else gloss),
                                    ref,'Fatiha runtime/export base meaning differs')
                            require(token['contextMeaning']==custom.get('contextMeaning',gloss),
                                    ref,'Fatiha runtime/export context meaning differs')
                            require(token['teacherNote']==custom.get('teacherNote',link[3] if len(link)>3 else source_clause['note']),
                                    ref,'Fatiha runtime/export teacher note differs')
                continue
            runtime_row=rows[number]
            require(runtime_row['wordCount']==len(canonical[ref]),ref,'runtime word count differs')
            for key in ('fullAyahEasy','teacherSummary'):
                require(runtime_row[key]==item[key],ref,'runtime/export '+key+' differs')
            compact=[]
            require(len(runtime_row['clauses'])==len(item['clauses']),ref,'runtime/export clause counts differ')
            for source,expanded_clause in zip(runtime_row['clauses'],item['clauses']):
                expected_meanings={}
                authored_meanings=authored_rows[ref].get('wordMeanings',{})
                target_starts={None:0}
                start_word=source['links'][0][0]
                for link in source['links']:
                    require(len(link)==5,ref,'runtime link lacks local note or base meaning')
                    first,last,gloss,note,base=link
                    text(base,ref+'.baseMeaning')
                    target_starts[f'w{first}' if first==last else f'g{first}_{last}']=first
                    for position in range(first,last+1):
                        token=expanded_clause['arTokens'][position-start_word]
                        require(token['id']==f'w{position}',ref,'runtime/export source positions differ')
                        if first!=last:
                            require(token.get('groupId')==f'g{first}_{last}' and token.get('groupMeaning')==gloss,
                                    ref,'runtime/export source groups differ')
                            custom=authored_meanings.get(str(position))
                            if custom:
                                expected_meanings[str(position)]=custom
                                for field,value in custom.items():
                                    require(token.get(field)==value,ref,'runtime/export grouped word meaning differs')
                        else:
                            require('groupId' not in token and token['baseMeaning']==base and token['teacherNote']==note,
                                    ref,'runtime/export standalone word meaning differs')
                require(source.get('wordMeanings',{})==expected_meanings,ref,'runtime grouped word meanings missing or stale')
                expected_hindi=[]
                for target in expanded_clause['hiTokens']:
                    segment=[target_starts.get(target['linkId']),target['text']]
                    if 'sharedLinkIds' in target:
                        segment.append([target_starts.get(owner) for owner in target['sharedLinkIds']])
                    expected_hindi.append(segment)
                require(source['hindi']==expected_hindi,
                        ref,'runtime/export Hindi span coordinates differ')
                clause={**source,'links':[link[:4] for link in source['links']],
                        'startWord':source['links'][0][0],'endWord':source['links'][-1][1],
                        'clauseHindi':''.join(segment[1] for segment in source['hindi'])}
                require(clause['clauseHindi']==expanded_clause['clauseHindi'],ref,'runtime/export clause text differs')
                require(clause.get('connector')==expanded_clause.get('connector'),ref,'connector differs')
                compact.append(clause)
            check_row({**runtime_row,'ref':ref,'clauses':compact},canonical)
        if surah>1:
            require(groups==entry.get('alignmentGroups') and words==entry.get('wordCount'),
                    str(surah),'manifest word/group count differs')
    expected_words=sum(len(words) for words in canonical.values())
    fatiha_words=sum(len(canonical[f'1:{ayah}']) for ayah in range(1,COUNTS[1]+1))
    require(manifest.get('wordCount')==expected_words and manifest.get('newWordCount')==expected_words-fatiha_words,
            'manifest','canonical word totals differ')
    require(totals['ayahs']==AYAH_COUNT,'runtime','incomplete default edition')
    return dict(totals)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('paths',nargs='*',type=Path)
    parser.add_argument('--surahs',default=f'{AUTHORED_SURAHS[0]}-{AUTHORED_SURAHS[-1]}')
    parser.add_argument('--allow-partial',action='store_true',help='development only: report incomplete coverage')
    parser.add_argument('--allow-pending-alignments',action='store_true',help='development only: report unauthored alignments')
    args=parser.parse_args()
    surahs=set()
    for part in args.surahs.split(','):
        ends=part.split('-');surahs.update(range(int(ends[0]),int(ends[-1])+1))
    require(surahs<=set(COUNTS),'scope',f'supported scope is surahs {SURAHS[0]}–{SURAHS[-1]}')
    paths=args.paths or [ROOT/'source-vault/easy-hindi']
    files=[]
    for path in paths:
        files.extend(sorted(path.glob('surah-*.json')) if path.is_dir() else [path])
    require(bool(files),'input','no authored surah JSON files found')
    canonical=canonical_words();found=set();stats=Counter()
    for path in files:
        require(path.is_file(),str(path),'missing data file')
        for row in read_rows(path):
            ref=row.get('ref')
            require(ref not in found,str(ref),'duplicate coordinate')
            require(isinstance(ref,str) and int(ref.split(':')[0]) in surahs,str(ref),'outside requested scope')
            found.add(ref);stats.update(check_row(row,canonical,allow_pending=args.allow_pending_alignments))
    expected={f'{s}:{a}' for s in surahs for a in range(1,COUNTS[s]+1)}
    missing=expected-found
    require(args.allow_partial or not missing,'coverage',f'{len(missing)} requested ayahs are missing')
    result={'check':'STRUCTURE_ONLY_NOT_SCHOLARLY_APPROVAL','ayahs':len(found),'expectedAyahs':len(expected),
            'missingAyahs':len(missing),**dict(stats)}
    result['readyForStructuralRelease']=not missing and not stats['pendingClauses']
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__':
    try:
        main()
    except (InvalidContent,ValueError,KeyError,TypeError) as exc:
        raise SystemExit('EASY HINDI CHECK FAILED: '+str(exc))
