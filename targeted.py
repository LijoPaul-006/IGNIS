from augmentation import *
from IGNIS_batch import api
from sponsor_trials import extract
folder=Path('data/scenarios/targeted')
folder.mkdir(exist_ok=True)
def group(s):
    return (s['units'],s['shift'])
def fit(rows):
    return ExtraTreesRegressor(n_estimators=240,min_samples_leaf=3,random_state=72).fit([features(s) for s,y in rows],[y for s,y in rows])
def errors(model,rows):
    return abs(model.predict([features(s) for s,y in rows])-np.array([y for s,y in rows]))
def setup():
    d=json.loads(Path('data/scenarios/adaption-first/expanded_report.json').read_text())
    aug=[(r['scenario'],r['risk']['ha']) for r in d['rows']]
    seeds={s['seed'] for s,y in aug}
    rng=random.Random(6281)
    base=generate(60,rng,seeds)+aug
    seeds.update(int(s['seed']) for s in csv.DictReader(open('reports/area_trials.csv')))
    val=generate(480,random.Random(92164),seeds)
    err=errors(fit(base),val)
    scores=[]
    for k in sorted(set(group(s) for s,y in val)):
        a=[v for (s,y),v in zip(val,err) if group(s)==k]
        scores.append(dict(group=k,n=len(a),mae=float(np.mean(a))))
    scores.sort(key=lambda x:-x['mae'])
    (folder/'design.json').write_text(json.dumps(dict(scores=scores,base=base,seeds=sorted(seeds))))
    print(scores,flush=True)
if __name__=='__main__' and not (folder/'design.json').exists():setup()
def request():
    state=folder/'job.json'
    if not state.exists():
        prompt='Generate simulated wildfire dispatch scenarios with steady wind throughout eight hours. Each enhanced_completion must be a JSON array of six distinct objects. Each object has exactly five integer fields: seed (random 5 digit number), origin (random row-major cell 0 through 4095 on a 64x64 grid), units (1 to 4), wind (0,90,180,270), shift (always 49, meaning no reversal). Vary crew counts, wind directions and ignition positions across the entire grid including interior and edges. Use different irregular seeds and origins in every example. No explanations or additional fields.'
        p=dict(dataset_prompt=prompt,rows=12,training_type='instruction_dataset')
        est=api('invent',dict(p,estimate=True))
        cost=float(est['estimated_credits'])
        print('Estimated credits',cost,flush=True)
        if not 0<=cost<=2 or float(est['available_credits'])<cost:raise SystemExit('Budget exceeded')
        with state.open('x') as f:json.dump(dict(request=p,estimate=cost),f)
        uid=api('invent',p)['id']
        state.write_text(json.dumps(dict(request=p,estimate=cost,id=uid)))
    uid=json.loads(state.read_text())['id']
    import time
    raw=folder/'source.jsonl'
    for _ in range(60):
        if raw.exists():break
        status=api(uid)['status']
        print(status,flush=True)
        if status=='succeeded':
            text=api(uid+'/download?file_format=jsonl',raw=True)
            if not text.lstrip().startswith('{'):
                import io
                text='\n'.join(json.dumps(r) for r in csv.DictReader(io.StringIO(text)))
            raw.write_text(text)
            break
        if status=='failed':raise SystemExit('Job failed')
        time.sleep(12)
    if not raw.exists():raise SystemExit('Pending')
    return extract(raw.read_text().splitlines())
if __name__=='__main__':
    cases,audit=request()
    print('Extracted',len(cases))
def evaluate(cases,audit):
    d=json.loads((folder/'design.json').read_text())
    used=set(d['seeds'])
    # Reserve all pilot seeds, including pilot control cases.
    generate(24,random.Random(1439),used)
    generate(360,random.Random(1539),used)
    base=d['base']
    saved=json.loads((folder/'local_controls.json').read_text())
    test=saved['test']
    used.update(s['seed'] for s,y in test)
    target=[]
    for row,s in cases:
        if s['shift']!=49 or s['seed'] in used:continue
        used.add(s['seed'])
        target.append((s,run(grid(s['seed']),s,'risk')[-1]['area']))
    n=len(target)
    if not n:raise ValueError('No eligible cases')
    control=saved['arms']['random'][:n]
    local=saved['arms']['steady'][:n]
    assert len(control)==len(local)==n
    arms=dict(current=[],random=control,steady=local,adaption=target)
    err={k:errors(fit(base+v),test) for k,v in arms.items()}
    report=dict(dataset=json.loads((folder/'job.json').read_text())['id'],n=n,extracted=len(cases),audit=audit,validation=d['scores'])
    for subset,mask in [('overall',np.ones(len(test),bool)),('steady_wind',np.array([s['shift']==49 for s,y in test]))]:
        draws=np.random.default_rng(42).integers(mask.sum(),size=(5000,mask.sum()))
        metrics={}
        for k,v in err.items():
            gain=(v-err['adaption'])[mask]
            metrics[k]=dict(mae=float(v[mask].mean()),gain=float(gain.mean()),ci=np.quantile(gain[draws].mean(axis=1),[.025,.975]).tolist())
        report[subset]=dict(n=int(mask.sum()),metrics=metrics)
        print(subset,report[subset],flush=True)
    (folder/'arms.json').write_text(json.dumps(arms))
    Path('reports/targeted.json').write_text(json.dumps(report,indent=2))
    with open('reports/targeted.csv','w') as f:
        w=csv.writer(f)
        w.writerow([*test[0][0],'actual_ha',*[k+'_abs_error' for k in arms]])
        for i,(s,y) in enumerate(test):w.writerow([*s.values(),y,*[v[i] for v in err.values()]])
if __name__=='__main__':evaluate(cases,audit)
