"""Run local controls before any targeted batch results are available."""
from targeted import *
d=json.loads((folder/'design.json').read_text())
used=set(d['seeds'])
generate(24,random.Random(1439),used)
generate(360,random.Random(1539),used)
test=generate(900,random.Random(95149),used)
control=generate(72,random.Random(4793),used)
local=[]
for s,_ in generate(72,random.Random(6951),used):
    s['shift']=49
    local.append((s,run(grid(s['seed']),s,'risk')[-1]['area']))
arms=dict(current=[],random=control,steady=local)
err={k:errors(fit(d['base']+v),test) for k,v in arms.items()}
r={}
for subset,mask in [('overall',np.ones(len(test),bool)),('steady_wind',np.array([s['shift']==49 for s,y in test]))]:
    draws=np.random.default_rng(42).integers(mask.sum(),size=(5000,mask.sum()))
    metrics={}
    for k,v in err.items():
        gain=(err['current']-v)[mask]
        metrics[k]=dict(mae=float(v[mask].mean()),gain=float(gain.mean()),ci=np.quantile(gain[draws].mean(axis=1),[.025,.975]).tolist())
    r[subset]=dict(n=int(mask.sum()),metrics=metrics)
assert not set(d['seeds']).intersection(s['seed'] for s,y in test)
assert len({s['seed'] for s,y in test+control+local})==1044
(folder/'local_controls.json').write_text(json.dumps(dict(test=test,arms=arms)))
Path('reports/local_controls.json').write_text(json.dumps(r,indent=2))
print(r)
