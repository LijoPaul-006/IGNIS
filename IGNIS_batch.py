"""Run once on the Mac with python3 ~/Downloads/IGNIS_batch.py"""
import json,sys,re,time,subprocess,io,csv,os
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
def api(path,payload=None,raw=False):
    token=(root/'.env').read_text().strip().partition('=')[2]
    if not re.fullmatch(r'pt_live_[A-Za-z0-9_-]+',token):sys.exit('Check IGNIS/.env')
    args=['curl','-fsS','--max-time','60','--header','@-']
    if payload:args+=['--json',json.dumps(payload)]
    r=subprocess.run(args+['https://api.prod.adaptionlabs.ai/api/v1/datasets/'+path],input='Authorization: Bearer '+token+'\n',capture_output=True,text=True)
    if r.returncode:sys.exit('Request stopped. Check Adaption dashboard before retrying. curl code '+str(r.returncode))
    return r.stdout if raw else json.loads(r.stdout)
def clean(row):
    v=row['enhanced_completion']
    if isinstance(v,str):v=json.loads(v.strip().removeprefix('```json').removesuffix('```').strip())
    limits=dict(seed=range(100000),origin=range(4096),units=range(1,5),wind=(0,90,180,270),shift=(6,18,49))
    if not isinstance(v,dict) or v.keys()!=limits.keys() or any(type(v[k])!=int or v[k] not in vals for k,vals in limits.items()):raise ValueError
    return v
def main():
    from backend.engine import simulate
    os.umask(0o077)
    folder=root/'data/scenarios/adaption-first'
    folder.mkdir(parents=True,exist_ok=True)
    state=folder/'job.json'
    if not state.exists():
        prompt=(root/'frontend/lab.inc').read_text().split('<p id="prompt">')[1].split('</p>')[0]
        p=dict(dataset_prompt=prompt,rows=12,training_type='instruction_dataset')
        est=api('invent',dict(p,estimate=True))
        cost=float(est['estimated_credits'])
        print('Estimated credits',cost,flush=True)
        if not 0<=cost<=2 or not float(est['available_credits'])>=cost:sys.exit('Outside approved budget. Stopped.')
        with state.open('x') as f:json.dump(dict(request=p,estimate=cost),f)
        job=api('invent',p)
        state.write_text(json.dumps(dict(request=p,estimate=cost,id=job['id'])))
    info=json.loads(state.read_text())
    uid=str(info.get('id',''))
    if not re.fullmatch('[a-zA-Z0-9_-]+',uid):sys.exit('Launch uncertain. Check Adaption dashboard. No repeat charge attempted.')
    print('Dataset',uid,flush=True)
    raw=folder/'source.jsonl'
    if not raw.exists():
        for _ in range(90):
            status=api(uid)['status']
            if status=='succeeded':break
            if status=='failed':sys.exit('Generation failed. Check Adaption.')
            time.sleep(10)
        else:sys.exit('Still pending. Repeat this command to resume.')
        text=api(uid+'/download?file_format=jsonl',raw=True)
        if text.lstrip().startswith('PK'):sys.exit('Download JSONL from Adaption and save as '+str(raw))
        if not text.lstrip().startswith('{'):
            text='\n'.join(json.dumps(r) for r in csv.DictReader(io.StringIO(text)))
        raw.write_text(text)
    rows=[];seen=set();rejected=duplicates=0
    for line in raw.read_text().splitlines():
        try:s=clean(json.loads(line))
        except (ValueError,TypeError,KeyError):rejected+=1;continue
        key=json.dumps(s,sort_keys=True)
        if key in seen:duplicates+=1;continue
        seen.add(key)
        r=simulate(s)
        def summary(frames):
            a=frames[-1]
            return dict(ha=a['area'],travel_m=a['travel']*100,actions=a['used'],extinction_min=None if a['active'] else 10*(len(frames)-1))
        a,b=map(summary,[r['nearest'],r['risk']])
        rows.append(dict(scenario=s,nearest=a,risk=b,saved_ha=a['ha']-b['ha']))
    if not rows:sys.exit('No valid rows. Review '+str(raw))
    (folder/'validated.jsonl').write_text('\n'.join(sorted(seen)))
    mean=sum(r['saved_ha'] for r in rows)/len(rows)
    (folder/'report.json').write_text(json.dumps(dict(dataset=uid,mean_saved_ha=mean,rejected=rejected,duplicates=duplicates,rows=rows),indent=2))
    print(len(rows),'valid,',rejected,'rejected,',duplicates,'duplicates. Mean simulated reduction (ha):',round(mean,2))
    print(folder)
    if sys.platform=='darwin':subprocess.run(['open',str(folder)])
if __name__=='__main__':main()
