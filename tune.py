"""Fit both 256-case arms with validation-only model selection. No API calls."""
import json,sys,joblib,csv
from pathlib import Path
import numpy as np
from sklearn.ensemble import ExtraTreesRegressor,RandomForestRegressor,GradientBoostingRegressor
from augmentation import features
from backend.engine import distance

def geometry(s):
    units,t,a,c,_=features(s)
    near=min(distance(s['origin'],i) for i in [650,693,3402,3445][:units])
    # Approximate available downwind and crosswind area under a reversal.
    left=63-a
    out=[near]
    for speed,width in [(0.65,12),(0.9,16),(1.1,21)]:
        reach=min(t,48)*speed
        reverse=(48-min(t,48))*speed
        span=min(a,reach+4)+min(left,4+max(0,reverse-reach))
        breadth=width+min(c,width)
        out.extend([span*breadth,min(reach,a),max(0,reach-a),min(63-a+min(reach,a),reverse),breadth])
    return out

def matrix(rows,mode):
    return np.asarray([features(s)+(geometry(s) if mode else []) for s,y in rows])
def model(kind,leaf):
    args=dict(min_samples_leaf=leaf,random_state=72)
    if kind=='gradient':return GradientBoostingRegressor(n_estimators=100,max_depth=2,learning_rate=.05,loss='huber',**args)
    return (ExtraTreesRegressor if kind=='extra' else RandomForestRegressor)(n_estimators=240,**args)

def select():
    d=json.loads(Path('reports/tune_validation.json').read_text())
    result={}
    for arm,rows in d['train'].items():
        scores=[]
        for mode in [0,1]:
            X=matrix(rows,mode);V=matrix(d['rows'],mode)
            for kind in ['extra','forest','gradient']:
                for leaf in [1,3,6,12]:
                    m=model(kind,leaf).fit(X,[y for s,y in rows])
                    mae=float(abs(m.predict(V)-[y for s,y in d['rows']]).mean())
                    scores.append(dict(kind=kind,leaf=leaf,geometry=mode,mae=mae))
        result[arm]=sorted(scores,key=lambda r:r['mae'])
        print(arm,result[arm][0],flush=True)
    Path('reports/tune_selection.json').write_text(json.dumps(result,indent=2))

def test():
    choice=json.loads(Path('reports/tune_selection.json').read_text())
    val=json.loads(Path('reports/tune_validation.json').read_text())
    d=json.loads(Path('reports/tune_holdout.json').read_text())
    assert val['train']==d['train']
    rows=d['rows']
    ids=lambda r:{s['seed'] for s,y in r}
    assert len(ids(rows))==1200 and len(ids(val['rows']))==500
    assert ids(rows).isdisjoint(ids(val['rows']))
    pred={}
    for arm,train in d['train'].items():
        assert ids(train).isdisjoint(ids(rows)|ids(val['rows']))
        for tag,p in [('original',dict(kind='extra',leaf=3,geometry=0)),('tuned',choice[arm][0])]:
            mode=p['geometry']
            m=model(p['kind'],p['leaf']).fit(matrix(train,mode),[y for s,y in train])
            pred[arm+'_'+tag]=m.predict(matrix(rows,mode))
            if tag=='tuned':joblib.dump((m,p),'models/'+arm+'_tuned.joblib',compress=3)
    y=np.array([v for s,v in rows])
    with open('reports/tune_predictions.csv','w') as f:
        w=csv.writer(f);w.writerow(['seed','shift','area',*pred])
        for i,(s,v) in enumerate(rows):w.writerow([s['seed'],s['shift'],v,*[a[i] for a in pred.values()]])
    results={}
    for name,mask in [('overall',np.ones(len(rows),bool)),('steady',np.array([s['shift']==49 for s,v in rows]))]:
        errors={k:abs(v-y)[mask] for k,v in pred.items()}
        draws=np.random.default_rng(72).integers(mask.sum(),size=(5000,mask.sum()))
        results[name]={'n':int(mask.sum())}
        for k,e in errors.items():
            diff=e-errors['Combined_tuned']
            results[name][k]=dict(mae=float(e.mean()),gain=float(diff.mean()),ci=np.quantile(diff[draws].mean(1),[.025,.975]).tolist())
    print(results)
    Path('reports/tune.json').write_text(json.dumps(results,indent=2))
if __name__=='__main__':
    {'select':select,'test':test}[sys.argv[1]]()
