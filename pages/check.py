import sys,json,subprocess
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from backend.engine import simulate
js="""const sim=require('./pages/engine.js'),c=require('./backend/nilgiris.json'),r=require('./frontend/results.json');process.stdout.write(JSON.stringify(sim(JSON.parse(process.argv[1]),c,r.samples)))"""
for k in range(15):
 s=dict(seed=[1,0,99999,54890,32][k%5],origin=2070,wind=90*(k%4),shift=[6,18,49][k%3],units=k%4+1,speed=[0,20,40,10,30][k%5],weather=k%3-1)
 if k<12:s.update(region=k%2,pair=k%3)
 else:s.update(forecast=k-12)
 a=simulate(s);b=json.loads(subprocess.check_output(['node','-e',js,json.dumps(s)]))
 for name in a:
  if a[name]!=b[name]:
   for i,(v,w) in enumerate(zip(a[name],b[name])):
    if v!=w:print(k,name,i,str(v)[:110],str(w)[:110]);break
   raise ValueError((k,name))
print('15 matched Python and browser simulations')
