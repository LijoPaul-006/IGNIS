"""Illustrative simulation. Units are cells and ten-minute ticks."""
import random, math
N=64
def grid(seed):
    rng=random.Random(seed)
    return [[round(500+120*math.sin(x/9)*math.cos(y/11)),
             round(.35+.65*rng.random(),3),round(.1+.4*rng.random(),3)]
            for y in range(N) for x in range(N)]

def nearby(i):
    for dy in (-1,0,1):
        for dx in (-1,0,1):
            if (dx or dy) and 0<=i%N+dx<N and 0<=i//N+dy<N:
                yield i+dx+N*dy,dx,dy

def distance(a,b):
    return abs(a%N-b%N)+abs(a//N-b//N)

def coordinate(units,fire,threat,remaining,travelled):
    """Match available crews by marginal spread potential and travel time."""
    bids=[]
    for n,(pos,cooldown,capacity) in enumerate(units):
        if cooldown or not capacity:continue
        for i,v in threat.items():
            if v<=0:continue
            steps=max(0,distance(pos,i)-1)
            ticks=max(0,(steps-1)//2)
            if ticks>=remaining or (travelled[n]>=30 and steps>6) or steps+travelled[n]>54:continue
            # Far targets are staging directions only. Replan each tick.
            value=v*(1+0.15*min(3,fire[i]-1))/(1+ticks)**2.2
            bids.append((-value,steps,n,i))
    plan={}
    taken=set()
    for _,_,n,i in sorted(bids):
        if n in plan or i in taken:continue
        plan[n]=i
        taken.add(i)
        if len(plan)==len(units):break
    return plan

def run(g,s,policy,prior=None):
    fire={s['origin']:4}
    burned=set(fire)
    units=[[p,0,8] for p in [650,693,3402,3445][:s['units']]]
    travelled=[0]*len(units)
    frames=[]
    travel=used=0
    for t in range(49):
        angle=(s['wind']+(180 if t>=s['shift'] else 0))%360
        wx,wy=math.cos(math.radians(angle)),math.sin(math.radians(angle))
        # Each scenario can introduce rain or drying after 90 minutes.
        weather=s.get('weather',0)
        onset=min(1,max(0,(t-9)/6))
        wet=weather*onset
        strength=s.get('speed',20)/20
        hazard={}
        edges=[]
        for i in sorted(fire):
            for j,dx,dy in nearby(i):
                if j in burned: continue
                h,f,m=g[j]
                length=math.hypot(dx,dy)
                p=.38*f*(1-min(.97,max(.02,m+(.38 if wet>0 else .16)*wet)))*math.exp(.65*strength*(dx*wx+dy*wy)/length+(h-g[i][0])/45)/length
                p=min(.95,p)
                hazard[j]=1-(1-hazard.get(j,0))*(1-p)
                edges.append((i,j,p))
        frames.append(dict(active=sorted(fire),risk=[i for i,p in hazard.items() if p>.3],
            agents=[u[:] for u in units],area=len(burned),travel=travel,used=used,wind=angle,weather=round(wet,2),travelled=travelled[:],targets=[None]*len(units)))
        if not fire or t==48: break
        threat=dict.fromkeys(fire,0.)
        for i,j,p in edges: threat[i]+=p*(1+3*prior[j] if prior else 1)
        plan=coordinate(units,fire,threat,48-t,travelled) if policy=="team" else None
        targets=set(fire)
        for num,u in enumerate(units):
            if u[1]: u[1]-=1; continue
            if not targets or not u[2]: continue
            def score(i):
                benefit=threat[i] if policy=='risk' else 0
                return (distance(u[0],i)-4*benefit,i)
            if plan is not None and num not in plan:continue
            a=plan[num] if plan is not None else min(targets,key=score)
            frames[-1]["targets"][num]=a
            targets.remove(a)
            for _ in range(2):
                if distance(u[0],a)<=1: break
                if u[0]%N!=a%N: u[0]+=1 if a%N>u[0]%N else -1
                else: u[0]+=N if a>u[0] else -N
                travel+=1
                travelled[num]+=1
            if distance(u[0],a)<=1:
                del fire[a]
                u[1]=1
                u[2]-=1
                used+=1
        nxt={i:v-1 for i,v in fire.items() if v>1}
        for i,j,p in edges:
            # Fixed random draw per directed edge and tick across policies
            k=((s['seed']*50+t)*4096+i)*4096+j
            z=(k^(k>>16))*0x45d9f3b & 0xffffffff
            z=(z^(z>>16))*0x45d9f3b & 0xffffffff
            if i in fire and z/2**32<p: nxt[j]=4
        fire=nxt
        burned.update(fire)
    return frames

def nilgiris(seed):
    import json
    from pathlib import Path
    cover=json.loads(Path(__file__).with_name('nilgiris.json').read_text())
    rng=random.Random(seed)
    terrain=[]
    for h,tree,other,water,built in cover:
        fuel=(.81*tree+.56*other+.08*(100-tree-other-water-built))/100
        if water>=50: fuel=0.
        terrain.append([h,round(fuel,4),round(.1+.4*rng.random(),3)])
    return terrain,cover

def simulate(s):
    index=None
    if isinstance(s,dict) and 'pair' in s:
        s=s.copy()
        pair=s.pop('pair')
        if type(pair)!=int or pair not in range(3) or 'forecast' in s:raise ValueError('Invalid comparison')
    else:pair=0
    left,right=[('nearest','risk'),('risk','team'),('nearest','team')][pair]
    if isinstance(s,dict) and 'forecast' in s:
        s=s.copy()
        index=s.pop('forecast')
    limits=dict(seed=(0,99999),origin=(0,4095),units=(1,4),wind=(0,359),shift=(1,49))
    if isinstance(s,dict):
        for k,bounds in [('weather',(-1,1)),('speed',(0,40)),('region',(0,1))]:
            if k in s: limits[k]=bounds
    if not isinstance(s,dict) or s.keys()!=limits.keys() or any(
        type(s[k])!=int or not lo<=s[k]<=hi for k,(lo,hi) in limits.items()):
        raise ValueError('Invalid scenario')
    if s.get('region'):
        if index is not None: raise ValueError('Forecast is from the US')
        g,cover=nilgiris(s['seed'])
        if g[s['origin']][1]==0: raise ValueError('Non-fuel origin')
        return dict(terrain=g,cover=cover,nearest=run(g,s,left),risk=run(g,s,right))
    g=grid(s['seed'])
    if index is not None:
        prior,tile=forecast_window(index)
        return dict(terrain=g,prior=prior,tile=tile,nearest=run(g,s,'risk'),risk=run(g,s,'risk',prior))
    return dict(terrain=g,nearest=run(g,s,left),risk=run(g,s,right))

def forecast_window(index):
    """6.4 km crop. Each original km retains one score across its 10x10 cells."""
    from pathlib import Path
    import json
    samples=json.loads((Path(__file__).resolve().parents[1]/'frontend/results.json').read_text())['samples']
    if type(index)!=int or not 0<=index<len(samples): raise ValueError
    sample=samples[index]
    p=sample['probability']
    center=max(range(4096),key=p.__getitem__)
    x,y=[min(576,max(0,a*10+5-32)) for a in (center%64,center//64)]
    return [max(0,p[((y+i//64)//10)*64+(x+i%64)//10])/10000 for i in range(4096)],sample['tile']
