from train import records,RAW
import sys,zipfile,hashlib,json
from pathlib import Path
with zipfile.ZipFile(sys.argv[1] if len(sys.argv)>1 else RAW) as z:
    seen={}
    groups={}
    for split in ['train','eval','test']:
        counts={}
        for a in records(z,split):
            k=hashlib.sha256(b''.join(t.tobytes() for t in a)).digest()
            if k in seen:counts[seen[k]]=counts.get(seen[k],0)+1
            seen.setdefault(k,split)
        groups[split]=counts
        print(split,counts,flush=True)
    Path('reports/duplicates.json').write_text(json.dumps(groups))
