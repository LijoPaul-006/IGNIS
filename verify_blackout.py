import csv,math
from blackout import available,packets,read,OUT,targets,cid,burn,units,xy
def load(name):
    with (OUT/name).open() as f:return list(csv.DictReader(f))
checkpoints=[(r['scenario_id'],int(r['cutoff_step'])) for r in read('checkpoints') if r['scenario_id'].startswith('BLIND')]
for s,t in checkpoints:
    for pack in packets.values():
        rows=available(pack,s,t)
        ids={r['packet_id'] for r in pack if r['scenario_id']==s and max(int(r['event_step']),int(r['available_step']))<=t}
        assert len(rows)==len(ids) and ids=={r['packet_id'] for r in rows}
pred=load('blackout_predictions.csv')
assert len(pred)==40960
last={}
for r,(s,t,i) in zip(pred,((s,t,i) for s,t in checkpoints for i in range(4096))):
    assert (r['scenario_id'],int(r['cutoff_step']),r['cell_id'])==(s,t,cid(i))
    a,b,c,d=[float(r[k]) for k in targets]
    assert 0<=a<=b<=1 and 0<=c<=d<=1 and b+d<=1+1e-9
    assert burn[i] or b+d==0
    assert last.get((s,i),0)<=b
    last[s,i]=b
rows=load('dispatch.csv')
assert len(rows)==60
state={};used=set()
for r,(s,t,u) in zip(rows,((s,t,u) for s,t in checkpoints for u in units)):
    key=s,u['unit_id']
    assert (r['scenario_id'],r['unit_id'])==key and int(r['cutoff_step'])==t
    origin,ready,stock=state.get(key,(u['start_cell'],0,int(u['capacity_cells'])))
    target=r['target'];i=int(target[1:])
    assert origin==r['origin'] and max(t,ready)<=int(r['depart_step'])
    small,big=sorted(abs(xy[int(origin[1:])]-xy[i]))
    m=100*(big+small*(math.sqrt(2)-1))
    assert abs(m-float(r['travel_m']))<.006
    arrival=int(r['arrival_step'])
    assert int(r['depart_step'])+math.ceil(m/(10*int(u['speed_m_per_min'])))<=arrival<=min(72,t+6)
    ready=arrival
    if r['action']!='Hold':
        assert (s,i) not in used and burn[i]
        used.add((s,i));stock-=1;ready+=math.ceil(int(u['cooldown_min'])/10)
    assert int(r['remaining'])==stock>=0 and int(r['ready_step'])==ready
    state[key]=target,ready,stock
print('Verified packet eligibility, 40960 forecasts and 60 unit decisions')
