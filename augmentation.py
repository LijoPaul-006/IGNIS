"""Matched training experiment for simulated area under risk-weighted dispatch."""
import json, random, csv
from pathlib import Path
import numpy as np
from sklearn.ensemble import ExtraTreesRegressor
import joblib
from backend.engine import grid, run

def features(s):
    x,y=s['origin']%64,s['origin']//64
    along,cross={0:(63-x,y),90:(63-y,x),180:(x,y),270:(y,x)}[s['wind']]
    return [s['units'],s['shift'],along,min(cross,63-cross),min(along,63-along)]

def generate(n,rng,used):
    rows=[]
    while len(rows)<n:
        seed=rng.randrange(100000)
        if seed in used:continue
        used.add(seed)
        s=dict(seed=seed,origin=rng.randrange(4096),units=rng.randint(1,4),
               wind=rng.choice([0,90,180,270]),shift=rng.choice([6,18,49]))
        rows.append((s,run(grid(seed),s,'risk')[-1]['area']))
    return rows

def main():
    d=json.loads(Path('data/scenarios/adaption-first/expanded_report.json').read_text())
    aug=[(r['scenario'],r['risk']['ha']) for r in d['rows']]
    rng=random.Random(6281)
    seeds={s['seed'] for s,_ in aug}
    base=generate(60,rng,seeds)
    control=generate(len(aug),rng,seeds)
    test=generate(150,rng,seeds)
    # All test terrain seeds are disjoint from every training arm.
    truth=np.array([y for _,y in test])
    pred={}
    report=dict(dataset=d['dataset'],test=len(test),models={})
    for name,rows in [('base',base),('control',base+control),('adaption',base+aug)]:
        model=ExtraTreesRegressor(n_estimators=240,min_samples_leaf=3,random_state=72)
        model.fit([features(s) for s,_ in rows],[y for _,y in rows])
        pred[name]=model.predict([features(s) for s,_ in test])
        err=pred[name]-truth
        report['models'][name]=dict(n=len(rows),mae=float(abs(err).mean()),rmse=float(np.sqrt((err**2).mean())))
        if name=='adaption':joblib.dump(model,'models/area_adaption.joblib',compress=3)
    draws=np.random.default_rng(72).integers(len(test),size=(5000,len(test)))
    for name in ['base','control']:
        gain=abs(pred[name]-truth)-abs(pred['adaption']-truth)
        report[name]=dict(gain=float(gain.mean()),ci=np.quantile(gain[draws].mean(axis=1),[.025,.975]).tolist(),wins=int((gain>0).sum()))
    with open('reports/area_trials.csv','w') as f:
        writer=csv.writer(f)
        writer.writerow([*test[0][0],'actual_ha',*pred])
        for i,(s,y) in enumerate(test):writer.writerow([*s.values(),y,*[v[i] for v in pred.values()]])
    Path('reports/augmentation.json').write_text(json.dumps(report,indent=2))
    print(report)
if __name__=='__main__':main()
