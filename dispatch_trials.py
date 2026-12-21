from backend.engine import run,nilgiris
import csv
from pathlib import Path
def trials(start=1):
    with Path(f'reports/dispatch_{start}.csv').open('w') as f:
        w=csv.writer(f)
        w.writerow(['seed','weather','policy','area_ha','travel_m','actions','extinction_min'])
        for seed in range(start,start+10):
            g,_=nilgiris(seed)
            for weather in (-1,0,1):
                s=dict(seed=seed,region=1,weather=weather,units=4,origin=2070,wind=0,speed=20,shift=18)
                for policy in ['nearest','risk','team']:
                    frames=run(g,s,policy)
                    r=frames[-1]
                    w.writerow([seed,weather,policy,r['area'],r['travel']*100,r['used'],10*(len(frames)-1) if not r['active'] else 'active'])
    with Path(f'reports/dispatch_{start}.csv').open() as f:
        rows=list(csv.DictReader(f))
    for pol in ['nearest','risk','team']:
        group=[r for r in rows if r['policy']==pol]
        print(pol, [round(sum(int(r[k]) for r in group)/30,2) for k in ('area_ha','travel_m','actions')],sum(r['extinction_min']!='active' for r in group))
if __name__=='__main__':
    import sys
    trials(int(sys.argv[1]) if len(sys.argv)>1 else 1)
