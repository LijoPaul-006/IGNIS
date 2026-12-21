"""Train from SSD. Run in IGNIS directory."""
from train import records,RAW,ROOT
import numpy as np, zipfile,sys,json,hashlib,joblib
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import average_precision_score
from scipy.ndimage import uniform_filter,distance_transform_edt
from pathlib import Path
rng=np.random.default_rng(72)
path=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/RAW
out={'audit':{},'scores':{}}
seen=set()
def load(split):
    xx=[];yy=[]; dup=invalid=tiles=positive=0
    with zipfile.ZipFile(path) as z:
        for a in records(z,split):
            tiles+=1
            key=hashlib.sha256(b''.join(v.tobytes() for v in a)).digest()
            dup+=key in seen
            if key in seen and split=='train':continue
            seen.add(key)
            prev,y,e,v,w=a
            good=((y==0)|(y==1))&np.isfinite(e+v+w)
            invalid+=int((~good).sum());positive+=int((y[good]==1).sum())
            idx=np.flatnonzero(good)
            if not len(idx):continue
            if split=='train':idx=rng.choice(idx,min(48,len(idx)),replace=False)
            fire=(prev==1).astype('f')
            def avg(f,k):return uniform_filter(f,k,mode='constant')
            d=distance_transform_edt(1-fire) if fire.any() else np.full(fire.shape,100)
            cols=[prev,e,v,w,d,avg((prev<0).astype('f'),5)]+[avg(fire,k) for k in (3,5,9,17,33)]
            xx.append(np.stack([x.ravel()[idx] for x in cols],1).astype('f'))
            yy.append(y.ravel()[idx].astype('uint8'))
    out['audit'][split]=dict(tiles=tiles,repeated=dup,excluded=invalid,positive=positive,rows=sum(map(len,yy)))
    print(split,out['audit'][split],flush=True)
    return np.concatenate(xx),np.concatenate(yy)
def evaluate(y,p,t=None):
    bins=np.clip((p*1000).astype(int),0,1000)
    def hist(mask):return np.bincount(bins[mask],minlength=1001)[::-1].cumsum()[::-1]
    a=hist(y==1);b=hist(y==0)
    f=2*a/(a+b+a[0])
    if t is None:t=int(f.argmax())
    return dict(cut=t,precision=float(a[t]/max(1,a[t]+b[t])),recall=float(a[t]/a[0]),f1=float(f[t]),tp=int(a[t]),fp=int(b[t]),fn=int(a[0]-a[t]),tn=int(b[0]-b[t]),ap=float(average_precision_score(y,bins)))
def predict(m,X):
    return np.concatenate([m.predict_proba(x)[:,1] for x in np.array_split(X,32)])
if __name__=='__main__':
    X,y=load('train')
    V,v=load('eval')
    best=-1
    for leaves,weight in [(9,1),(23,1),(23,4)]:
        name=f'{leaves} leaves · {weight}× positive weight'
        m=HistGradientBoostingClassifier(max_leaf_nodes=leaves,max_iter=65,learning_rate=.09,min_samples_leaf=80,early_stopping=False,random_state=72)
        m.fit(X,y,sample_weight=np.where(y,weight,1))
        r=evaluate(v,predict(m,V))
        print(name,r,flush=True);out['scores'][name]=r
        if r['f1']>best:
            winner=m;best=r['f1'];cut=r['cut'];out['selected']=name
    del V,v
    joblib.dump((winner,cut),'models/lab.joblib')
    T,t=load('test')
    out['test']=evaluate(t,predict(winner,T),cut)
    print(out['test'],flush=True)
    Path('reports/lab.json').write_text(json.dumps(out,indent=2))
