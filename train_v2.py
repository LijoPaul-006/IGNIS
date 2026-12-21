"""Run with Python 3.10+ and NumPy. Stream the original fixed-schema TFRecords."""
import json,struct,zipfile,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
RAW=Path('data/raw/next-day-wildfire-spread.zip')
def records(z,split):
    for name in sorted(z.namelist()):
        if '_'+split+'_' not in name: continue
        with z.open(name) as f:
            while header:=f.read(12):
                n=struct.unpack('<Q',header[:8])[0]
                if n!=213297: raise ValueError((name,n))
                b=f.read(n)
                if len(b)!=n or len(f.read(4))!=4: raise EOFError(name)
                def field(key):
                    tag=b'\n'+bytes([len(key)])+key.encode()+bytes.fromhex('12888001128480010a808001')
                    return np.frombuffer(b,'<f4',4096,b.index(tag)+len(tag)).reshape(64,64)
                yield [field(k) for k in ['PrevFireMask','FireMask','erc','NDVI','vs']]
def features(prev,erc,ndvi,wind):
    fire=(prev==1).astype('i4')
    def count(r):
        a=np.pad(fire,((r+1,r),(r+1,r))).cumsum(0).cumsum(1)
        d=2*r+1
        return a[d:,d:]-a[:-d,d:]-a[d:,:-d]+a[:-d,:-d]
    base=(((prev+1).astype(int)*6+np.searchsorted([0,1,2,4,7],count(1)))*6+
          np.searchsorted([0,1,4,10,25],count(3)))
    # Distinguish isolated detections from larger fronts and nearby missing coverage.
    base=base*5+np.searchsorted([0,6,25,100],count(9))
    fire=(prev==-1).astype('i4')
    base=base*3+np.searchsorted([0,4],count(1))
    group=((base*5+np.searchsorted([20,40,60,80],erc))*4+
           np.searchsorted([2000,4000,6000],ndvi))*3+np.searchsorted([2,5],wind)
    return base,group
def score(tp,fp,fn):
    return 2*tp/max(1,2*tp+fp+fn)
def main(path):
    stats={}; samples=[]
    with zipfile.ZipFile(path) as z:
        for split in ['train','eval','test']:
            pos=np.zeros(97200); total=pos.copy()
            persistence=np.zeros(3,dtype=int); tiles=0
            for prev,y,e,v,w in records(z,split):
                tiles+=1
                valid=((y==0)|(y==1))&np.isfinite(e+v+w)&((prev==0)|(prev==1)|(prev==-1))
                base,g=features(np.where(np.isin(prev,[-1,0,1]),prev,-1),e,v,w)
                total+=np.bincount(g[valid],minlength=len(total))
                pos+=np.bincount(g[valid],weights=y[valid],minlength=len(total))
                persistence+=[np.sum(valid&(prev==1)&(y==1)),np.sum(valid&(prev==1)&(y==0)),np.sum(valid&(prev!=1)&(y==1))]
                if split=='test' and len(samples)<12 and valid.sum()>3600 and (y==1).sum()>=20:
                    samples.append(dict(tile=tiles,previous=np.nan_to_num(prev,nan=-1).astype(int).ravel().tolist(),
                        actual=np.where(valid,y,-1).astype(int).ravel().tolist(),
                        probability=np.where(np.isfinite(e+v+w),np.floor(model[g]*10000+1e-8),-1).astype(int).ravel().tolist()))
            assert tiles
            row=dict(tiles=tiles,valid=int(total.sum()),excluded=int(tiles*4096-total.sum()),positive=int(pos.sum()))
            if split=='train':
                coarse=lambda arr:arr.reshape(-1,60).sum(1)
                prior=(coarse(pos)+10*pos.sum()/total.sum())/(coarse(total)+10)
                model=(pos+50*np.repeat(prior,60))/(total+50)
            else:
                def metrics(t):
                    yes=model>=t
                    tp=int(pos[yes].sum()); fp=int(total[yes].sum())-tp; fn=int(pos.sum())-tp
                    return dict(tp=tp,fp=fp,fn=fn,f1=score(tp,fp,fn),precision=tp/max(1,tp+fp),recall=tp/max(1,tp+fn))
                if split=='eval':
                    threshold=max([i/1000 for i in range(1,501)],key=lambda t:metrics(t)['f1'])
                row.update(metrics(threshold),threshold=threshold,persistence=float(score(*persistence)))
            stats[split]=row
            print(split,row,flush=True)
    (ROOT/'models/spread_v2.json').write_text(json.dumps(dict(probabilities=model.tolist(),threshold=threshold)))
    (ROOT/'frontend/results_v2.json').write_text(json.dumps(dict(stats=stats,samples=samples)))
if __name__=='__main__':
    main(sys.argv[1] if len(sys.argv)>1 else ROOT/RAW)
