import csv,json,math,unittest
from pathlib import Path

data=json.loads(Path('frontend/core.json').read_text())

class OfficialReplay(unittest.TestCase):
    def test_metrics(self):
        m=data['model']
        self.assertEqual(m['train']+m['test'],12000)
        self.assertLess(m['brier'],m['constant'])
        self.assertEqual(len(data['trials']),180)
        with open('reports/core.csv') as f:
            self.assertEqual(list(csv.DictReader(f)),[{k:str(v) for k,v in r.items()} for r in data['trials']])
        self.assertEqual({(r['seed'],r['hour'],r['policy']) for r in data['trials']},
            {(s,h,p) for s in range(101,121) for h in (0,8,16) for p in ('nearest','distance','guided')})

    def test_constraints(self):
        for case in data['cases']:
            self.assertEqual(len(case['runs']),6)
            for key,frames in case['runs'].items():
                seen=set()
                for t,f in enumerate(frames):
                    self.assertEqual(f['step'],t)
                    self.assertEqual(len(f['crews']),int(key[-1]))
                    seen.update(f['fire'])
                    self.assertEqual(len(seen),f['area'])
                    self.assertTrue(all(i not in seen and 0<=i<4096 and 0<=p<=100 for i,p in f['risk']))
                    self.assertEqual(f['actions'],sum(int(u['capacity_cells'])-crew[2] for u,crew in zip(data['units'],f['crews'])))
                    if key.startswith('guided'):self.assertLessEqual(f['travel'],5000*len(f['crews']))
                    if not t:continue
                    for old,new,u in zip(frames[t-1]['crews'],f['crews'],data['units']):
                        self.assertLessEqual(math.dist(old[:2],new[:2]),10*int(u['speed_m_per_min'])+1.5)
                        self.assertGreaterEqual(new[2],0)
                        self.assertIn(old[2]-new[2],(0,1))
                        if old[3]:self.assertEqual(old[:3],new[:3])
                        self.assertEqual(new[3],math.ceil(int(u['cooldown_min'])/10) if old[2]!=new[2] else max(0,old[3]-1))
                self.assertTrue(len(frames)==49 or not frames[-1]['fire'])

    def test_replay_matches_report(self):
        for case in data['cases']:
            for p in ('nearest','guided'):
                r,=[r for r in data['trials'] if (r['hour'],r['seed'],r['policy'])==(case['hour'],case['seed'],p)]
                last=case['runs'][p+'6'][-1]
                for k in ('travel','actions','area'):self.assertEqual(last[k],r[k])
                self.assertEqual(last['step']*10,r['minutes'])
                self.assertEqual(not last['fire'],r['extinct'])
