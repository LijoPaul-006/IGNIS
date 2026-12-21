from backend.engine import simulate
import csv
from pathlib import Path
with Path('reports/nilgiris.csv').open('w') as f:
    w=csv.writer(f)
    w.writerow(['seed','weather','nearest_ha','risk_ha','saved_ha','nearest_travel_m','risk_travel_m','nearest_actions','risk_actions'])
    for seed in range(1,11):
        for weather in (-1,0,1):
            d=simulate(dict(seed=seed,region=1,weather=weather,units=4,origin=2070,wind=0,speed=20,shift=18))
            a,b=[d[k][-1] for k in ('nearest','risk')]
            w.writerow([seed,weather,a['area'],b['area'],a['area']-b['area'],100*a['travel'],100*b['travel'],a['used'],b['used']])
