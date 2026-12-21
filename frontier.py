"""Train a near-front classifier. Run from IGNIS with the archive path."""
from lab import records, path, evaluate, HistGradientBoostingClassifier
import numpy as np, hashlib, json, zipfile, joblib
from pathlib import Path
from scipy.ndimage import uniform_filter, distance_transform_edt

def features(prev,e,v,w):
    fire=(prev==1).astype('f')
    def avg(x,k):return uniform_filter(x,k,mode='constant')
    d=distance_transform_edt(1-fire) if fire.any() else np.full(prev.shape,100)
    missing=(prev<0).astype('f')
    return np.stack([prev,e,v,w,d,avg(missing,5),avg(missing,17),
                     avg(v,7)-v,avg(e,7)-e]+[avg(fire,k) for k in (3,5,9,17,33,51)]
                     +[np.full_like(fire,fire.sum())],-1).astype('f')

def batches(split):
    rng=np.random.default_rng(72)
    seen=set()
    with zipfile.ZipFile(path) as z:
        for tile,a in enumerate(records(z,split),1):
            key=hashlib.sha256(b''.join(x.tobytes() for x in a)).digest()
            repeat=key in seen
            if repeat and split=='train':continue
            seen.add(key)
            prev,y,e,v,w=a
            ok=((y==0)|(y==1))&np.isfinite(e+v+w)
            X=features(prev,e,v,w)
            if split=='train':
                near=X[:,:,4]<=3
                groups=[np.flatnonzero(ok&mask) for mask in (near,~near)]
                idx=np.concatenate([rng.choice(g,min(limit,len(g)),replace=False) for g,limit in zip(groups,[128,32])])
            else:idx=np.flatnonzero(ok)
            yield X.reshape(-1,X.shape[-1])[idx],y.ravel()[idx].astype('uint8'),repeat,tile

def score_split(model,split,cut=None):
    prob=[];labels=[];unique=[];batch=[]
    for x,y,repeat,tile in batches(split):
        batch.append(x);labels.append(y);unique.append(np.full(len(y),not repeat))
        if len(batch)==64:
            prob.append(model.predict_proba(np.concatenate(batch))[:,1]);batch=[]
    if batch:prob.append(model.predict_proba(np.concatenate(batch))[:,1])
    p=np.concatenate(prob);y=np.concatenate(labels);u=np.concatenate(unique)
    result=evaluate(y,p,cut)
    if split=='test':result['unique']=evaluate(y[u],p[u],cut)
    return result

if __name__=='__main__':
    rows=list(batches('train'))
    X,y=[np.concatenate([r[i] for r in rows]) for i in (0,1)]
    del rows
    report=dict(rows=len(y),positive=int(y.sum()))
    print(report,flush=True)
    model=HistGradientBoostingClassifier(max_leaf_nodes=19,max_iter=95,learning_rate=.075,
        min_samples_leaf=180,l2_regularization=3,early_stopping=False,random_state=72).fit(X,y)
    del X,y
    print('Fitted',flush=True)
    report['eval']=score_split(model,'eval')
    cut=report['eval']['cut']
    print(report,flush=True)
    joblib.dump((model,cut),'models/frontier.joblib')
    report['test']=score_split(model,'test',cut)
    print(report,flush=True)
    Path('reports/frontier.json').write_text(json.dumps(report,indent=2))
