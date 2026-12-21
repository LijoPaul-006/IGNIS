"""Estimate only. Never starts a generation job."""
from pathlib import Path
import json,subprocess,re
root=Path(__file__).resolve().parent
key=(root/'.env').read_text().strip().split('=',1)[1]
if not re.fullmatch(r'pt_live_[A-Za-z0-9_-]+',key):raise SystemExit('Invalid key format')
prompt=(root/'frontend/lab.inc').read_text().split('<p id="prompt">')[1].split('</p>')[0]
payload=dict(dataset_prompt=prompt,rows=12,estimate=True,training_type='instruction_dataset')
r=subprocess.run(['curl','-sS','--max-time','25','--header','@-','--json',json.dumps(payload),'-w','\n%{http_code}','https://api.prod.adaptionlabs.ai/api/v1/datasets/invent'],input='Authorization: Bearer '+key+'\n',text=True,capture_output=True)
body,_,code=r.stdout.rpartition('\n')
print('HTTP',code,'curl',r.returncode)
if r.returncode:print(r.stderr.replace(key,'[hidden]')[:180])
try:data=json.loads(body)
except ValueError:raise SystemExit('No JSON returned')
if code=='200':
 print({k:data.get(k) for k in ['estimated_credits','available_credits']})
else:print(str(data).replace(key,'[hidden]')[:350])
