"""Read-only polling. Never submit another job."""
from targeted import *
import time,subprocess,sys
state=folder/'job.json'
uid=json.loads(state.read_text())['id']
assert uid
for i in range(120):
    try:
        status=api(uid+'/status')['status']
    except (Exception,SystemExit):
        time.sleep(30)
        continue
    print(status,flush=True)
    if status=='failed':sys.exit('Generation failed')
    if status=='succeeded':
        evaluate(*request())
        subprocess.run([sys.executable,'publish_lab.py'],check=True)
        subprocess.run([sys.executable,'-B','-m','unittest','discover','-s','tests'],check=True)
        break
    time.sleep(30)
