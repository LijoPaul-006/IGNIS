"""Stress-test fixed policies under a changed spread process with frozen dispatch predictions."""
import csv
from core_trials import fit,environment,simulate

model,_=fit()
env=environment(model)
with open('reports/sensitivity.csv','w') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow(['hazard_multiplier','seed','hour','policy','area_ha','travel_m','minutes_capped','extinct'])
    for factor in (.8,1.2):
        for seed in range(201,211):
            for h in (0,8,16):
                for p in ('nearest','distance','guided'):
                    r,_=simulate(env,seed,h,p,hazard=factor)
                    w.writerow([factor,seed,h,p,r['area'],r['travel'],r['minutes'],int(r['extinct'])])
