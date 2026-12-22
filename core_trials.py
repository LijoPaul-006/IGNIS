"""Rebuild the offline official-data comparison. No network access required."""
import csv, json, math
from pathlib import Path
import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.special import expit
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score
from blackout import Z,F,M,burn,units,read,windfield,ign,xy

def unique(name):
    return list({tuple(r.values()):r for r in read('core_reference/'+name)}.values())

def fit():
    rows=unique('historical_transitions')
    cols='fuel_density moisture slope_deg wind_toward_target_ms distance_m'.split()
    a=np.array([[float(r[k] or 'nan') for k in cols] for r in rows])
    y=np.array([int(r['ignited_next_step']) for r in rows])
    train=np.array([int(r['scenario_id'])<96 for r in rows])
    a=np.where(np.isnan(a),np.nanmedian(a[train],axis=0),a)
    model=LogisticRegression(max_iter=1000).fit(a[train],y[train])
    p=model.predict_proba(a[~train])[:,1]
    return model,dict(train=int(train.sum()),test=int((~train).sum()),
        auc=roc_auc_score(y[~train],p),brier=brier_score_loss(y[~train],p),
        constant=brier_score_loss(y[~train],np.full(len(p),y[train].mean())),
        coefficients=dict(zip(cols,model.coef_[0].tolist())),intercept=model.intercept_[0])

def environment(model):
    rows=unique('weather')
    # Each hourly station field uses that hour alone. Missing speeds are excluded.
    fields=[windfield([dict(r,event_step=h) for r in rows if int(r['hour'])==h],h) for h in range(24)]
    assert all(n>0 for _,n in fields)
    src=[];dst=[]
    for i,(x,y) in enumerate(xy):
        if not burn[i]: continue
        for a in (-1,0,1):
            for b in (-1,0,1):
                j=i+a+64*b
                if (a or b) and 0<=x+a<64 and 0<=y+b<64 and burn[j]:
                    src.append(i);dst.append(j)
    i,j=map(np.array,(src,dst))
    dx,dy=(xy[j]-xy[i]).T
    length=np.hypot(dx,dy)
    slope=np.clip(np.degrees(np.arctan2(Z[j]-Z[i],100*length)),-30,30)
    f,m,s,w,d=model.coef_[0]
    fixed=model.intercept_[0]+f*F[j]+s*slope+d*100*length
    prob=[]
    for (u,v,t,rh),_ in fields:
        moisture=np.clip(M+.002*(rh-45)-.004*(t-22),0,1)
        wind=np.clip((dx*u[i]+dy*v[i])/length,-12,12)
        prob.append(expit(fixed+m*moisture[j]+w*wind))
    return i,j,prob

def simulate(env,seed,hour,policy,count=6,record=False,hazard=1.):
    i,j,probs=env
    pos=xy[[int(r['start_cell'][1:]) for r in units[:count]]].astype(float)*100
    speed,stock,cool=np.array([[int(r[k]) for k in ('speed_m_per_min','capacity_cells','cooldown_min')] for r in units[:count]]).T
    ready=np.zeros(count,int)
    active=np.zeros(4096,int); active[ign['CAL01']]=4
    affected=active>0
    odometer=np.zeros(count);distance=0.;actions=0;frames=[]
    rng=np.random.default_rng(seed)
    for step in range(49):
        fire=np.flatnonzero(active)
        h=(hour+step//6)%24
        edges=np.flatnonzero((active[i]>0)&~affected[j])
        p=probs[h][edges]
        threat=np.bincount(i[edges],weights=p,minlength=4096)
        risk=1-np.exp(np.bincount(j[edges],weights=np.log1p(-p),minlength=4096))
        front=np.flatnonzero(risk>0)
        if record:
            frames.append(dict(step=step,area=int(affected.sum()),travel=round(distance),actions=actions,
                fire=fire.tolist(),risk=[[int(k),round(100*risk[k])] for k in front],
                crews=[[round(x),round(y),int(n),max(0,int(r-step))] for (x,y),n,r in zip(pos,stock,ready)]))
        if not len(fire) or step==48:break
        ids=np.flatnonzero((stock>0)&(ready<=step)&((odometer<5000) if policy!="nearest" else True))
        delta=xy[fire][None,:,:]*100-pos[ids,None,:]
        dist=np.linalg.norm(delta,axis=2)
        eta=np.maximum(1,np.ceil(dist/(10*speed[ids,None])))
        if policy=='nearest':
            cost=dist
        else:
            # Avoid spending stock on cells that cannot spread. Include a hold option.
            benefit=((threat[fire] if policy=="guided" else .5)+.05)*np.minimum(active[fire],2)/eta**2
            cost=np.column_stack((.00045*dist-benefit,np.zeros((len(ids),len(ids)))))
        orders=[]
        for a,b in zip(*linear_sum_assignment(cost)):
            if b>=len(fire):
                # Stage idle units toward the perimeter while the fire is small.
                if step<5:
                    b=dist[a].argmin()
                    travel=min(max(0,dist[a,b]-300),10*speed[ids[a]])
                    pos[ids[a]]+=delta[a,b]*(travel/max(1e-8,dist[a,b]))
                    distance+=travel;odometer[ids[a]]+=travel
                continue
            u=ids[a];k=fire[b]
            travel=min(dist[a,b],10*speed[u])
            if policy!="nearest":travel=min(travel,5000-odometer[u])
            odometer[u]+=travel
            pos[u]+=delta[a,b]*(travel/max(1e-8,dist[a,b]))
            distance+=travel
            if dist[a,b]<=travel:orders.append((u,k,travel/(10*speed[u])))
        # Spread during transit. Identical draws by directed edge and time in both policies.
        # Treat contact as stopping further spread for the remaining fraction of the interval.
        exposure=np.ones(4096)
        for u,k,frac in orders: exposure[k]=frac
        hit=j[edges[rng.random(len(i))[edges]<1-(1-p)**(hazard*exposure[i[edges]])]]
        active=np.maximum(active-1,0)
        for u,k,frac in orders:
            if active[k] or frac<1:
                active[k]=0;stock[u]-=1;actions+=1
                ready[u]=step+1+math.ceil(cool[u]/10)
        active[hit]=4;affected[hit]=True
    return dict(area=int(affected.sum()),travel=round(distance),actions=actions,
                minutes=step*10,extinct=not len(fire)),frames

def main():
    model,metrics=fit();env=environment(model)
    print(metrics,flush=True)
    out=dict(model=metrics,units=units,cases=[],trials=[])
    for hour in (0,8,16):
        for seed in range(101,121):
            case=dict(hour=hour,seed=seed,runs={})
            for count in ([4,5,6] if seed==101 else [6]):
                for policy in ('nearest','guided','distance'):
                    result,frames=simulate(env,seed,hour,policy,count,seed==101)
                    if count==6:out['trials'].append(dict(hour=hour,seed=seed,policy=policy,**result))
                    if frames and policy!='distance':case['runs'][policy+str(count)]=frames
            if case['runs']:out['cases'].append(case)
    # Publish specifications, not raw station measurements or terrain.
    out['units']=[{k:r[k] for k in ('unit_id','capacity_cells','speed_m_per_min','cooldown_min')} for r in units]
    Path('frontend/core.json').write_text(json.dumps(out,separators=(',',':'),allow_nan=False))
    with open('reports/core.csv','w') as f:
        writer=csv.DictWriter(f,fieldnames=out['trials'][0],lineterminator='\n');writer.writeheader();writer.writerows(out['trials'])
    for name in ('nearest','guided','distance'):
        a=[r for r in out['trials'] if r['policy']==name]
        print(name,[np.mean([r[k] for r in a]) for k in ('area','travel','actions','minutes','extinct')])
if __name__=='__main__':main()
