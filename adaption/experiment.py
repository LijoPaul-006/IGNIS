"""Offline paired policy experiment. Execute from IGNIS with python3 adaption/experiment.py."""
import sys, json, random, csv, hashlib
from pathlib import Path
from multiprocessing import Pool
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from backend.engine import grid,run
from tune import matrix,model
import numpy as np
out=root/'adaption'
def load(path):return json.loads((root/path).read_text())
def evaluate(s):
    g=grid(s['seed'])
    a=[run(g,s,p)[-1] for p in ('risk','team')]
    return [[r['area'],r['travel']*100,r['used']] for r in a]
def main():
    t=load('reports/tune_holdout.json')['train']
    combined=[s for s,y in t['Combined']]
    earlier=[r['scenario'] for r in load('data/scenarios/adaption-first/expanded_report.json')['rows']]
    targeted=[s for s,y in load('data/scenarios/targeted/arms.json')['adaption']]
    assert combined[60:130]==earlier and combined[193:]==targeted
    rng=random.Random(81003)
    def scenario(i,n,shift):
        return dict(seed=i,origin=rng.randrange(4096),wind=rng.choice([0,90,180,270]),units=n,shift=shift)
    excluded=set(load('data/scenarios/targeted/design.json')['seeds'])
    for phase in ['validation','holdout']:
        exp=load('reports/tune_'+phase+'.json')
        for group in [exp['rows'],*exp['train'].values()]: excluded.update(s['seed'] for s,_ in group)
    seeds=iter(rng.sample(sorted(set(range(10000,100000))-excluded),733))
    def replace(group):return [dict(s,seed=next(seeds),origin=rng.randrange(4096)) for s in group]
    def key(s):return tuple(s[k] for k in ('seed','origin','units','wind','shift'))
    local=combined[:60]+replace(earlier)+combined[130:193]+replace(targeted)
    test=[scenario(next(seeds),1+i%4,[6,18,49][i//4%3]) for i in range(600)]
    assert all(len({key(s) for s in group})==256 for group in [local,combined])
    cases={key(s):s for s in local+combined+test}
    assert len(cases)==989
    with Pool(6) as pool:labels=dict(zip(cases,pool.map(evaluate,cases.values())))
    def x(group):return matrix([(s,0) for s in group],1)
    def y(group):return np.array([labels[key(s)] for s in group])
    def train(group):
        vals=y(group)
        return model('extra',3).fit(x(group),vals[:,0,0]-vals[:,1,0]).predict(x(test))
    pred=[train(g) for g in [local,combined]]
    # Export exact tree thresholds and leaf values for offline inference.
    forests=[]
    variation=[]
    for group in (local,combined):
        vals=y(group)
        trainx=matrix([(s,0) for s in group],1)
        output=vals[:,0,0]-vals[:,1,0]
        for seed in [72,*range(10)]:
            fit=model('extra',3).set_params(random_state=seed).fit(trainx,output)
            if seed==72:
                trees=[]
                for est in fit.estimators_:
                    tr=est.tree_
                    trees.append([[int(tr.feature[i]),float(tr.threshold[i]),int(tr.children_right[i])] if tr.children_left[i]>=0 else [float(tr.value[i,0,0])] for i in range(tr.node_count)])
                forests.append(trees)
            variation.append(fit.predict(x(test)))
    (out/'forests.json').write_text(json.dumps(forests,separators=(',',':')))
    values=y(test)[:,:,0]
    sweep=[float(np.where(p>0,values[:,1],values[:,0]).mean()) for p in variation]
    print('Repeated fits',np.round(np.subtract(sweep[:11],sweep[11:]),2))
    (out/'sweep.json').write_text(json.dumps(dict(seeds=[72,*range(10)],local=sweep[:11],combined=sweep[11:])))
    arms=['risk','team','local','combined']
    actual=y(test)
    idx=np.arange(len(test))
    results=np.stack([actual[:,0],actual[:,1]]+[actual[idx,(p>0).astype(int)] for p in pred],axis=1)
    summary={}
    for shift in [0,6,18,49]:
        a=results[[not shift or s['shift']==shift for s in test]]
        diff=a[:,2,0]-a[:,3,0]
        ci=np.percentile(np.random.default_rng(500).choice(diff,(10000,len(a))).mean(1),[2.5,97.5])
        summary[shift]=dict(n=len(a),means=a.mean(0).round(3).tolist(),delta=float(diff.mean()),ci=ci.tolist(),wins=int((diff>0).sum()),losses=int((diff<0).sum()))
    with (out/'paired.csv').open('w') as f:
        w=csv.writer(f);w.writerow([*test[0],'risk_ha','team_ha','risk_m','team_m','local_predicted_gain','combined_predicted_gain'])
        for i,s in enumerate(test):w.writerow([*s.values(),*actual[i,:,0],*actual[i,:,1],*[p[i] for p in pred]])
    from sponsor_trials import extract
    refs={}
    for folder in ('adaption-first','targeted'):
        accepted,_=extract((root/'data/scenarios'/folder/'source.jsonl').read_text().splitlines())
        for row,s in accepted:refs[folder,key(s)]=row
    trace=[]
    for i,s in enumerate(earlier+targeted):
        a,b=labels[key(s)]
        trace.append(dict(**s,row=refs['adaption-first' if i<70 else 'targeted',key(s)],batch='initial' if i<70 else 'targeted',risk=a,team=b))
    hashes={p:hashlib.sha256((root/p).read_bytes()).hexdigest() for p in ['data/scenarios/'+n+'/source.jsonl' for n in ('adaption-first','targeted')]}
    (out/'results.json').write_text(json.dumps(dict(summary=summary,trace=trace,hashes=hashes),allow_nan=False))
    print(summary[0])
if __name__=='__main__': main()
