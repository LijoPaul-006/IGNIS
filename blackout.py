"""IGNIS | THE BLACKOUT. Run from IGNIS with requirements-lab installed."""
import csv,json,math
from pathlib import Path
from collections import defaultdict,Counter
import numpy as np
from scipy.ndimage import gaussian_filter as blur, distance_transform_edt as edt
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.optimize import linear_sum_assignment
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
D=Path('data/blackout')
OUT=Path('mission')
N=4096
idx=np.arange(N)
x,y=idx%64,idx//64
xy=np.column_stack((x,y))
def read(name):
    with (D/(name+'.csv')).open() as f:return list(csv.DictReader(f))
def cell(r):return int(r['cell_id'][1:])
def cid(i):return f'C{i:04d}'
def smooth(v,s):return blur(v.reshape(64,64),s).ravel()
def dist(mask):return edt(~mask.reshape(64,64)).ravel() if mask.any() else np.full(N,90.)
def terrain():
    g=defaultdict(list)
    for r in read('core_reference/terrain'):
        g[cell(r)].append(r)
    arr=[]
    for i in idx:
        rows=g[i]
        assert all(int(r['x_m'])==100*x[i] and int(r['y_m'])==100*y[i] for r in rows)
        cover=Counter(r['land_cover'] for r in rows).most_common(1)[0][0]
        el=np.median([float(r['elevation'])*(.3048 if r['elevation_unit']=='ft' else 1) for r in rows])
        vals=[[float(r[k]) for r in rows if r[k] and 0<=float(r[k])<=1] for k in ['fuel_density','fuel_moisture']]
        arr.append([el,*[np.median(v) if v else np.nan for v in vals],['rock','grass','shrub','forest'].index(cover)])
    z,f,m,c=np.array(arr).T
    for v in [f,m]:
        for k in range(4):
            bad=(c==k)&np.isnan(v)
            if bad.any():v[bad]=np.nanmedian(v[c==k])
    return z,f,m,c
Z,F,M,C=terrain()
burn=C!=0
sources=[r['source_id'] for r in read('sensor_sources')]
units=read('core_reference/resources')
ign={r['scenario_id']:int(r['initial_ignition_cell'][1:]) for r in read('scenario_catalog')}
packets={k:read(k+'_packets') for k in ('thermal','weather')}
targets=['burning_now','affected_now','new_affected_3','new_affected_6']
def available(rows,s,t):
    # Never let a later duplicate replace an earlier observation.
    seen=set();out=[]
    for r in rows:
        if r['scenario_id']!=s or int(r['available_step'])>t or int(r['event_step'])>t:continue
        if r['packet_id'] in seen:continue
        seen.add(r['packet_id']);out.append(r)
    return out
def windfield(rows,t):
    valid=[]
    for r in rows:
        try:
            v=float(r['wind_speed'])/(3.6 if r['speed_unit']=='km/h' else 1)
            a,temp,rh=map(float,[r['wind_from_deg'],r['temp_c'],r['humidity_pct']])
        except ValueError:continue
        if not(0<=v<=45 and 0<=a<=360 and -40<=temp<=60 and 0<=rh<=100):continue
        a=math.radians(a)
        valid.append([int(r['event_step']),float(r['x_m'])/100,float(r['y_m'])/100,-v*math.sin(a),v*math.cos(a),temp,rh])
    if not valid:return np.tile([[0],[0],[25],[50]],(1,N)),0
    v=np.array(valid)
    v=v[v[:,0]>=v[:,0].max()-9]
    w=np.exp((v[:,0]-t)/2.6)/(20+(x[:,None]-v[:,1])**2+(y[:,None]-v[:,2])**2)
    return ((w@v[:,3:])/w.sum(1)[:,None]).T,len(v)
def history():
    h=list({tuple(r.values()):r for r in read('core_reference/historical_transitions')}.values())
    X=[[float(r[k] or '.24') for k in ('fuel_density','moisture','slope_deg','wind_toward_target_ms','distance_m')] for r in h]
    return LogisticRegression(max_iter=500).fit(X,[int(r['ignited_next_step']) for r in h])
def travel(model,wx,wy,start):
    rows=[];cols=[];cost=[]
    for dx,dy in [(1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,1),(1,-1),(-1,-1)]:
        i=idx[burn&(x+dx>=0)&(x+dx<64)&(y+dy>=0)&(y+dy<64)]
        j=i+dx+64*dy
        i,j=i[burn[j]],j[burn[j]]
        length=math.hypot(dx,dy)
        slope=np.degrees(np.arctan((Z[j]-Z[i])/(100*length)))
        wind=(wx[i]*dx+wy[i]*dy)/length
        prob=model.predict_proba(np.column_stack([F[j],M[j],slope,wind,np.full(len(j),length*100)]))[:,1]
        rows.extend(i);cols.extend(j);cost.extend(length/(.6+prob))
    return np.minimum(120,dijkstra(csr_matrix((cost,(rows,cols)),shape=(N,N)),indices=start))
def observe(s,t,model):
    rows=available(packets['thermal'],s,t)
    wr=available(packets['weather'],s,t)
    (wx,wy,temp,rh),nw=windfield(wr,t)
    start=ign[s]
    radial=np.hypot(x-x[start],y-y[start])
    prior=travel(model,wx,wy,start)
    obs=[];signals=defaultdict(list)
    for r in rows:
        try:v=float(r['thermal_value'])/(100 if r['thermal_unit']=='pct' else 1)
        except ValueError:continue
        if not 0<=v<=1:continue
        i=cell(r);age=t-int(r['event_step']);src=sources.index(r['source_id'])
        obs.append((i,age,src,v,float(r['quality_hint'])))
        signals[i,age].append((src,v))
    conflicts={k for k,v in signals.items() if len(set(p for p,_ in v))>1 and np.ptp([a for _,a in v])>.45}
    i,age,src,v,q=np.array(obs).T
    i=i.astype(int);src=src.astype(int)
    weight=(.1+.9*q**2)*np.array([.35 if k in conflicts else 1 for k in zip(i,age)])
    def bins(w):return np.bincount(i,weights=w,minlength=N)
    cols=[F,M,C,radial/(t+1),prior/t]
    hot=np.clip((v-.52)/.4,0,1)
    status=[]
    for k in range(len(sources)):
        mask=src==k
        recent=mask&(age<=6)
        # Compare source reliability using recent quality and cold/background offset.
        bias=max(0,np.quantile(v[recent],.25)-.22) if recent.any() else 0
        trust=np.mean(q[recent])/(1+4*bias) if recent.any() else 0
        weight[mask]*=max(.08,trust)
        status.append([sources[k],int(recent.sum()),round(float(trust),3)])
        for window in [6,100]:
            u=weight*(age<=window)*mask
            cols.extend([bins(u),bins(u*hot),smooth(bins(u*hot),2)])
    for a,b in [(0,2),(0,6),(3,9),(7,16),(0,100)]:
        u=weight*(age>=a)*(age<=b)
        hit=bins(u*hot)
        total=bins(u)
        cols.extend([hit,total,bins(u*v),dist(hit>.18)])
        for scale in [1.25,3,6]:
            m=smooth(hit,scale);den=smooth(total,scale)
            cols.extend([m,den,m/(.005+den),smooth(bins(u*v),scale)/(.005+den)])
    # Recency of probable fire and change across spatial scales.
    last=np.full(N,90.)
    use=(hot*weight)>.18
    np.minimum.at(last,i[use],age[use])
    cols.extend([last,dist(last<=4),smooth(np.minimum(last,15),3)])
    coverage=bins((age<=6)*1.)>0
    meta=dict(thermal=len(obs),rejected=len(rows)-len(obs),weather=nw,conflicts=len(conflicts),sources=status,
              wind=[round(float(wx.mean()),2),round(float(wy.mean()),2)],coverage=int(coverage.sum()),observed=np.packbits(coverage).tobytes().hex())
    return np.column_stack(cols),meta
def fit(X,Y):
    # Mutually exclusive classes: untouched, affected inactive, active, new 30, new 31–60.
    label=np.select([Y[:,0]==1,Y[:,1]==1,Y[:,2]==1,Y[:,3]==1],[2,1,3,4],default=0)
    return HistGradientBoostingClassifier(max_iter=47,max_leaf_nodes=8,min_samples_leaf=35,learning_rate=.08,l2_regularization=2,early_stopping=False,random_state=42).fit(X[np.tile(burn,len(X)//N)],label[np.tile(burn,len(X)//N)])
def predict(model,X,previous,start):
    p=model.predict_proba(X)
    affected=np.maximum(previous,p[:,1]+p[:,2])
    affected[start]=1
    factor=(1-affected)/np.maximum(1e-10,1-p[:,1]-p[:,2])
    out=np.column_stack([p[:,2],affected,p[:,3]*factor,(p[:,3]+p[:,4])*factor])
    out[~burn]=0
    return np.round(np.clip(out,0,1),7)

def dispatch(s,t,p,state,used):
    # One candidate per sector per assignment. Six zero-value standby slots.
    score=[]
    details=[]
    for u in units:
        name=u['unit_id']
        origin,ready,stock=state.get(name,(int(u['start_cell'][1:]),0,int(u['capacity_cells'])))
        delta=np.abs(xy-xy[origin])
        meters=100*(delta.max(1)+(math.sqrt(2)-1)*delta.min(1))
        depart=max(t,ready)
        eta=depart+np.ceil(meters/(10*int(u['speed_m_per_min']))).astype(int)
        risk=np.where(eta<=t+3,p[:,2]+.6*(p[:,3]-p[:,2]),p[:,3]-p[:,2])
        active=p[:,0]*np.exp(-.45*(eta-t))
        val=np.maximum(active,risk)
        gain=(val-.22*val*(1-val))*(.6+F)*np.exp(-.12*(eta-t))
        gain[(eta>t+6)|(~burn)|used|(stock<=0)]=0
        score.append(gain)
        details.append((origin,stock,depart,eta,meters,active,risk))
    sector=(y//3)*22+x//3
    picks=np.zeros((6,484),int)
    table=np.zeros((6,490))
    for j,g in enumerate(score):
        np.maximum.at(table[j],sector,g)
        best=np.where(g==table[j,sector])[0]
        picks[j,sector[best]]=best
    plans=[]
    for j,k in zip(*linear_sum_assignment(-table)):
        u=units[j];name=u['unit_id']
        origin,stock,depart,eta,meters,active,risk=details[j]
        hold=table[j,k]<.005
        i=origin if hold else int(picks[j,k])
        arrival=int(eta[i])
        ready=arrival if hold else arrival+math.ceil(int(u['cooldown_min'])/10)
        if not hold:
            stock-=1;used[i]=True
        state[name]=(i,ready,stock)
        plans.append(dict(scenario_id=s,cutoff_step=t,unit_id=name,origin=cid(origin),target=cid(i),
            action='Hold' if hold else 'Protect' if risk[i]>=active[i] else 'Suppress',
            depart_step=depart,arrival_step=arrival,travel_m=round(float(meters[i]),2),remaining=stock,ready_step=ready))
    return plans

def save(name,rows):
    with (OUT/name).open('w',newline='') as file:
        w=csv.DictWriter(file,fieldnames=list(rows[0]))
        w.writeheader();w.writerows(rows)

def run():
    OUT.mkdir(exist_ok=True)
    h=history()
    cuts=[18,30,42,54,66]
    truth=read('calibration_truth')
    X=np.vstack([observe('CAL01',t,h)[0] for t in cuts])
    Y=np.array([[int(r[k]) for k in targets] for r in sorted(truth,key=lambda r:(int(r['cutoff_step']),cell(r)))])
    split=3*N
    m=fit(X[:split],Y[:split])
    prev=np.zeros(N);test=[]
    for a in range(split,len(X),N):
        p=predict(m,X[a:a+N],prev,ign['CAL01'])
        test.append(p);prev=p[:,1]
    estimate=np.vstack(test)
    metrics={}
    for j,k in enumerate(targets):
        z=Y[split:,j];v=estimate[:,j]
        metrics[k]=dict(brier=round(float(np.mean((z-v)**2)),5),constant=round(float(np.mean((z-Y[:split,j].mean())**2)),5),ap=round(float(average_precision_score(z,v)),5))
    print(metrics,flush=True)
    (OUT/'validation.json').write_text(json.dumps(metrics,indent=2))
    m=fit(X,Y)
    frames=[];rows=[];plans=[]
    for s in ['BLIND01','BLIND02']:
        prev=np.zeros(N);state={};used=np.zeros(N,bool)
        for t in cuts:
            features,meta=observe(s,t,h)
            p=predict(m,features,prev,ign[s])
            assert np.all(p[:,1]>=prev) and np.all(p[:,0]<=p[:,1]) and np.all(p[:,2]<=p[:,3]) and np.all(p[:,1]+p[:,3]<=1+1e-8)
            prev=p[:,1]
            plan=dispatch(s,t,p,state,used)
            plans.extend(plan)
            frames.append(dict(s=s,t=t,**meta,plan=plan,p=np.rint(p.T*10000).astype(int).tolist()))
            rows.extend(dict(scenario_id=s,cutoff_step=t,cell_id=cid(i),**dict(zip(targets,row))) for i,row in enumerate(p))
    save('blackout_predictions.csv',rows)
    save('dispatch.csv',plans)
    (OUT/'frames.json').write_text(json.dumps(dict(frames=frames,metrics=metrics,cover=C.astype(int).tolist()),separators=(',',':')))
if __name__=='__main__':run()
