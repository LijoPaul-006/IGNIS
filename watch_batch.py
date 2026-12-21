"""Resume the existing Adaption job only. No creation or payment endpoint."""
from pathlib import Path
import json,time,sys,subprocess,re,os
os.chdir(Path(__file__).resolve().parent)
import IGNIS_batch as batch
folder=Path('data/scenarios/adaption-first')
uid=json.loads((folder/'job.json').read_text())['id']
assert re.fullmatch('[0-9a-f-]{36}',uid)
call=batch.api
def existing(path,payload=None,raw=False):
    if payload is not None or path not in [uid,uid+'/status',uid+'/download?file_format=jsonl']:raise RuntimeError('Read only')
    return call(path,raw=raw)
batch.api=existing
for i in range(120):
    if (folder/'report.json').exists():break
    try:
        d=existing(uid+'/status')
    except (Exception,SystemExit):
        print("Status check unavailable. Retrying in 30 seconds.",flush=True)
        time.sleep(30);continue
    print('Existing batch:',d['status'],'| rows:',d.get('row_count') or 'pending',flush=True)
    if d['status']=='failed':sys.exit('Generation failed')
    if d['status']=='succeeded':
        time.sleep(20)
        if not (folder/'report.json').exists():batch.main()
        break
    time.sleep(30)
if (folder/'report.json').exists():
    subprocess.run([sys.executable,'publish_lab.py'],check=True)
    print('Published — http://127.0.0.1:8769/forecast#adaption')
else: print('Still waiting. Run this same command to resume.')
