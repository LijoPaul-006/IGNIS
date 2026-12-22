from pathlib import Path
import json
p=Path(__file__).resolve().parent
s=(p/'page.in').read_text()
for name,path in [('ENGINE','../pages/engine.js'),('DATA','results.json'),('FOREST','forests.json'),('CSV','paired.csv')]:
    v=(p/path).read_text()
    s=s.replace('__'+name+'__',json.dumps(v) if name=='CSV' else v)
(p/'IGNIS-Adaption.html').write_text(s)
