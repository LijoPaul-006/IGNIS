"""Export candidate predictions for the same 12 historical examples."""
from frontier import features,records,path
import numpy as np,json,joblib,zipfile
from pathlib import Path
model,cut=joblib.load('models/frontier.joblib')
examples={s['tile']:s for s in json.loads(Path('frontend/results.json').read_text())['samples']}
pred={}
with zipfile.ZipFile(path) as archive:
    for i,(prev,y,e,v,w) in enumerate(records(archive,'test'),1):
        if i not in examples:continue
        s=examples[i]
        assert np.array_equal(prev.ravel(),s['previous'])
        valid=np.array(s['actual'])>=0
        assert np.array_equal(y.ravel()[valid],np.array(s['actual'])[valid])
        X=features(prev,e,v,w)
        scores=model.predict_proba(X.reshape(-1,X.shape[-1]))[:,1]
        pred[i]=np.flatnonzero(valid & (scores>=cut/1000)).tolist()
        if len(pred)==len(examples):break
assert len(pred)==12
Path('reports/frontier_tiles.json').write_text(json.dumps(pred))
