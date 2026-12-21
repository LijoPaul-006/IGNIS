from targeted import *
d=json.loads((folder/'design.json').read_text())
base=d['base'][:60]+[(s,y) for s,y in d['base'][60:] if s['shift']!=49]
old=[(s,y) for s,y in d['base'][60:] if s['shift']==49]
used=set(d['seeds'])
control=generate(len(old),random.Random(1439),used)
test=generate(360,random.Random(1539),used)
mask=np.array([s['shift']==49 for s,y in test])
report={'steady_n':int(mask.sum()),'total':len(test)}
for k,rows in [('base',base),('random',base+control),('old_steady',base+old)]:
    err=errors(fit(rows),test)
    report[k]=dict(n=len(rows),overall=float(err.mean()),steady=float(err[mask].mean()))
print(report)
Path('reports/pilot.json').write_text(json.dumps(report,indent=2))
