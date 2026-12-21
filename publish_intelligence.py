"""Refresh the judge view from local, trusted IGNIS outputs."""
import json,html,re
from pathlib import Path
import joblib
def load(k): return json.loads(Path(k+'.json').read_text())
def report(k): return load('reports/'+k)
arms=load('data/scenarios/targeted/arms')
training=report('tune_holdout')
target=report('targeted')
configs=report('tune_selection')
model,choice=joblib.load('models/Combined_tuned.joblib')
assert choice==configs['Combined'][0]
n=target['n']
assert training['train']['Combined'][-n:]==arms['adaption']
assert training['train']['Combined'][:-n]==training['train']['Local126'][:-n]
weights=model.feature_importances_
groups=['Crew count','Wind reversal timing','Downwind clearance','Crosswind clearance','Nearest axial edge','Closest crew distance','Projected spread area','Forward reach','Edge overshoot','Return reach','Crosswind breadth']
importance=dict(zip(groups,list(weights[:6])+list(weights[6:].reshape(3,5).sum(axis=0))))
d=dict(audit=report('lab')['audit'],front=report('frontier'),batch=target['dataset'],samples=arms['adaption'],extracted=target['extracted'],local=len(arms['steady']),train=len(training['train']['Combined']),valid=len(report('tune_validation')['rows']),configs=configs,results=report('tune'),importance=importance,blackout=load('mission/validation'))
page=Path('intelligence_view.html').read_text().replace('__DATA__',json.dumps(d,separators=(',',':')).replace('<','\\u003c'))
Path('mission/Intelligence.html').write_text(page)
for name in ['index','forecast']:
    path=Path('frontend/'+name+'.html')
    s=path.read_text().replace('href="/forecast"><svg','href="/forecast#intelligence"><svg',1)
    if name=='forecast':
        s=re.sub('<!--intel-->.*?<!--end-intel-->','',s,flags=re.S)
        frame='<!--intel--><iframe id="intel" hidden title="Model Lab" style="width:100%;border:none;height:calc(100dvh - 65px)" srcdoc="'+html.escape(page)+'"></iframe><!--end-intel-->'
        s=s.replace('</nav>', '</nav>'+frame,1)
        if "getElementById('intel')" not in s:
            s=s.replace(" document.querySelector('main').hidden=key==='blackout'", """ document.getElementById('intel').hidden=key!=='intelligence'
 document.querySelector('main').hidden=key==='blackout'||key==='intelligence'""")
            s=s.replace("hist||key==='blackout'||key==='adaption'?location.hash:''","hist||key==='blackout'||key==='adaption'?location.hash:'#intelligence'")
    assert 'href="/forecast#intelligence"' in s
    path.write_text(s)
