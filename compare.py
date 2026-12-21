from backend.engine import simulate
import csv
from pathlib import Path
with (Path(__file__).parent/'reports/dispatch.csv').open('w') as f:
    out=csv.writer(f)
    out.writerow(['tile','seed','local_ha','guided_ha','local_travel_m','guided_travel_m','difference_ha'])
    for i in range(12):
        for seed in range(1,4):
            r=simulate(dict(seed=seed,origin=2070,units=4,wind=0,shift=18,forecast=i))
            a,b=r['nearest'][-1],r['risk'][-1]
            out.writerow([r['tile'],seed,a['area'],b['area'],100*a['travel'],100*b['travel'],a['area']-b['area']])
