"""Install alongside existing IGNIS files. Only patch recognised source anchors."""
from pathlib import Path
import shutil,sys
source=Path(__file__).resolve().parent
root=Path(sys.argv[1]).expanduser().resolve() if len(sys.argv)>1 else Path.cwd()
dest=root/'adaption'
if not (root/'backend/engine.py').is_file():sys.exit('Pass the IGNIS project folder as the argument.')
plans=[]
for name,anchor,insert,marker in [
 ('app.py','files={',"""files={'/adaption.html':('../adaption/IGNIS-Adaption.html','text/html'),""","/adaption.html"),
 ('pages/build.py','out.mkdir(exist_ok=True,parents=True)',"""out.mkdir(exist_ok=True,parents=True)
shutil.copyfile('adaption/IGNIS-Adaption.html',out/'adaption.html')""","IGNIS-Adaption.html"),
 ('frontend/forecast.html','<article class="trial" id="adaption">','<article class="trial" id="adaption"><p><a href="./adaption.html" style="color:#ffba82;font-weight:bold">Explore Adaption dispatch decisions ↗</a></p>','./adaption.html')]:
    p=root/name
    s=p.read_text()
    if marker in s:continue
    if s.count(anchor)!=1:sys.exit('Unrecognised version: '+name)
    plans.append((p,s.replace(anchor,insert,1)))
if dest!=source:
    if dest.exists():sys.exit('Existing adaption directory preserved. Install from inside that directory instead.')
    shutil.copytree(source,dest,ignore=shutil.ignore_patterns('__pycache__'))
for p,s in plans:p.write_text(s)
print('Installed. Restart the local server and open /adaption.html')
