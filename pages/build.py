"""Build the public demo from the repository root. Copy only runtime assets."""
from pathlib import Path
import shutil,sys
out=Path(sys.argv[1])
out.mkdir(exist_ok=True,parents=True)
shutil.copyfile('adaption/IGNIS-Adaption.html',out/'adaption.html')
(out/'.nojekyll').touch()
for f in ['docs/OTY081-IGNIS.pdf','docs/OTY081-IGNIS.mp4','frontend/core.json','reports/core.csv','backend/nilgiris.json','frontend/style.css','frontend/results.json','pages/engine.js','navigation/NOTICES.txt']:
 shutil.copyfile(f,out/Path(f).name)
for name in ['index.html','forecast.html','app.js','core.html']:
 s=Path('frontend',name).read_text()
 s=s.replace("fetch('/simulate',","ignisSimulation(")
 for quote in ["'",'"','&quot;']:
  s=s.replace(quote+'/forecast',quote+'/IGNIS/forecast.html').replace(quote+'/?',quote+'/IGNIS/?')
  if name=='core.html':continue
  for file in ['style.css','app.js','results.json','']:
   s=s.replace(quote+'/'+file+quote,quote+'/IGNIS/'+file+quote)
 if name.endswith('.html'):
  s=s.replace('<body ', '<script src="./engine.js"></script>\n<body ',1)
 assert '/simulate' not in s
 (out/name).write_text(s)
