"""Rebuild previous training arms, exclude prior seeds and reserve new evaluation cases."""
from blend import load,random,generate,run,grid,json,Path
def main():
    d=load('design')
    a=load('arms')
    c=load('local_controls')
    # Same sampling order as blend.py. Replay pilot draws without simulating.
    def draw(n,seed):
        rng=random.Random(seed)
        out=[]
        while len(out)<n:
            k=rng.randrange(100000)
            if k in used:continue
            used.add(k)
            out.append(dict(seed=k,origin=rng.randrange(4096),units=rng.randint(1,4),wind=rng.choice([0,90,180,270]),shift=rng.choice([6,18,49])))
        return out
    # Reproduce the exact exclusions at the pilot stage.
    used=set(d['seeds'])|{s['seed'] for rows in [c['test'],*a.values()] for s,y in rows}
    draw(24,1439);draw(360,1539)
    used.update(s['seed'] for rows in c['arms'].values() for s,y in rows)
    extra=[]
    for s in draw(63,198):
        s['shift']=49
        extra.append((s,run(grid(s['seed']),s,'risk')[-1]['area']))
    draw(600,29183)
    shared=d['base']+a['steady']
    train={'Combined':shared+a['adaption'],'Local126':shared+extra}
    assert all(len(v)==256 for v in train.values())
    for split,n,seed in [('validation',500,86574),('holdout',1200,93617)]:
        rows=generate(n,random.Random(seed),used)
        Path('reports/tune_'+split+'.json').write_text(json.dumps(dict(train=train,rows=rows)))
        print(split,len(rows),flush=True)
if __name__=='__main__':main()
