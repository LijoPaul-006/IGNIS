"""Compare both policies on matched synthetic trials. Run with python3 benchmark.py."""
import csv
from pathlib import Path
from statistics import mean
from backend.engine import simulate

def benchmark():
    rows=[]
    for seed in range(1,6):
        for shift in (6,49):
            s=dict(seed=seed,origin=2070,units=4,wind=0,shift=shift)
            result=simulate(s)
            row=dict(s)
            for key in ('nearest','risk'):
                frames=result[key]
                last=frames[-1]
                row[key+'_ha']=last['area']
                row[key+'_actions']=last['used']
                row[key+'_travel_m']=last['travel']*100
                row[key+'_extinction_min']='>480' if last['active'] else (len(frames)-1)*10
            row['area_saved_ha']=row['nearest_ha']-row['risk_ha']
            rows.append(row)
    out=Path(__file__).resolve().parent/'reports'/'synthetic_benchmark.csv'
    out.parent.mkdir(exist_ok=True)
    with out.open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(out)
    print('Synthetic trials:',len(rows),'Mean affected area reduction (ha):',mean(r['area_saved_ha'] for r in rows))
if __name__=='__main__':
    benchmark()
