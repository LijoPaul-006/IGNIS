"""Offline exploratory comparison on the previously evaluated 900 cases."""
from targeted import folder,fit,features,generate,run,grid
import joblib
import json,random
from pathlib import Path
import numpy as np
def load(name):return json.loads((folder/(name+'.json')).read_text())
def main():
    base=load('design')['base']
    arms=load('arms')
    local,ai=arms['steady'],arms['adaption']
    test=load('local_controls')['test']
    seeds=lambda rows:{s['seed'] for s,y in rows}
    assert len(seeds(test))==900 and not seeds(test)&seeds(base+local+ai)
    assert len(seeds(local+ai))==126 and len(ai)==len(local)==63
    rng=random.Random(72)
    groups={'Local':local,'Adaption':ai,'Mixed':rng.sample(local,32)+rng.sample(ai,31),'Combined':local+ai}
    used=seeds(test+base+local+ai+arms['random'])|set(load('design')['seeds'])
    generate(24,random.Random(1439),used)
    generate(360,random.Random(1539),used)
    used.update(seeds(load('local_controls')['arms']['steady']+load('local_controls')['arms']['random']))
    extra=[]
    for s,_ in generate(63,random.Random(198),used):
        s['shift']=49
        extra.append((s,run(grid(s['seed']),s,'risk')[-1]['area']))
    groups['Local126']=local+extra
    fresh=generate(600,random.Random(29183),used)
    test=test+fresh
    X=[features(s) for s,y in test]
    truth=np.array([y for s,y in test])
    models={k:fit(base+v) for k,v in groups.items()}
    joblib.dump(models['Combined'],'models/combined_area.joblib',compress=3)
    predictions={k:model.predict(X) for k,model in models.items()}
    predictions['Average']=(predictions['Local']+predictions['Adaption'])/2
    report={}
    old=json.loads(Path('reports/targeted.json').read_text())
    steady=np.array([s['shift']==49 for s,y in test])
    prior=np.arange(len(test))<900
    for key,mask in [('steady_wind',steady&prior),('overall',prior),('fresh',~prior),('fresh_steady',steady&~prior)]:
        errors={k:abs(p-truth)[mask] for k,p in predictions.items()}
        for name,ref in [('Local','steady'),('Adaption','adaption')]:
            if key in old:assert np.isclose(errors[name].mean(),old[key]['metrics'][ref]['mae'])
        draws=np.random.default_rng(72).integers(mask.sum(),size=(5000,mask.sum()))
        report[key]={}
        for k,e in errors.items():
            r={'mae':float(e.mean()),'n':len(e)}
            for name in ['Local','Adaption','Local126']:
                gain=errors[name]-e
                r[name]=[float(gain.mean()),*np.quantile(gain[draws].mean(1),[.025,.975]).tolist()]
            report[key][k]=r
    for key,v in report.items():print(key,v["Combined"],{k:round(m["mae"],2) for k,m in v.items()})
    Path('reports/blend.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__':main()
