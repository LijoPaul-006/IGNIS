"""Recover only complete five-field JSON objects. Preserve raw Adaption returns."""
import json,re
from pathlib import Path
from IGNIS_batch import clean
from backend.engine import run,grid
base=Path('data/scenarios/adaption-first')
def extract(lines):
    seen=set()
    accepted=[]
    audit=[]
    for number,line in enumerate(lines,1):
        text=json.loads(line)['enhanced_completion']
        if not isinstance(text,str):text=json.dumps(text)
        stats=dict(row=number,accepted=0,invalid=0,duplicates=0)
        for obj in re.findall(r'\{[^{}]*\}',text):
            try:s=clean({'enhanced_completion':obj})
            except ValueError:
                stats['invalid']+=1
                continue
            key=json.dumps(s,sort_keys=True)
            if key in seen:stats['duplicates']+=1;continue
            seen.add(key)
            accepted.append((number,s))
            stats['accepted']+=1
        audit.append(stats)
    return accepted,audit

if __name__=='__main__':
    cases,audit=extract((base/'source.jsonl').read_text().splitlines())
    result=dict(dataset=json.loads((base/'job.json').read_text())['id'],audit=audit,rows=[])
    for number,s in cases:
        g=grid(s['seed'])
        row=dict(source_row=number,scenario=s)
        for policy in ('nearest','risk','team'):
            frames=run(g,s,policy)
            f=frames[-1]
            row[policy]=dict(ha=f['area'],travel_m=f['travel']*100,actions=f['used'],extinction_min=None if f['active'] else 10*(len(frames)-1))
        result['rows'].append(row)
    print(audit,len(cases))
    assert cases
    (base/'expanded.jsonl').write_text(''.join(json.dumps(s)+'\n' for n,s in cases))
    (base/'expanded_report.json').write_text(json.dumps(result,indent=2))
    for k in ['nearest','risk','team']:
        print(k,[round(sum(r[k][m] for r in result['rows'])/len(cases),2) for m in ['ha','travel_m','actions']])
