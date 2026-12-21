import unittest
from backend.engine import simulate
import json
from pathlib import Path
case=json.loads(Path('docs/example.json').read_text())
class TestReplay(unittest.TestCase):
    def test_repeat(self):
        self.assertEqual(simulate(case),simulate(case))
    def test_limits(self):
        for x in [-1,4096,True]:
            with self.assertRaises(ValueError): simulate(dict(case,origin=x))
    def test_bounds(self):
        for i in (0,4095,2070):
            r=simulate(dict(case,origin=i))
            self.assertEqual(len(r['terrain']),4096)
            self.assertEqual(r['nearest'][0],r['risk'][0])
            for k in ('nearest','risk'):
                last=0
                for t,f in enumerate(r[k]):
                    self.assertTrue(last<=f['area']<=4096)
                    last=f['area']
                    self.assertEqual(f['wind'],90 if t<6 else 270)
                    self.assertLessEqual(f['travel'],6*t)
                    self.assertEqual(f['used']+sum(u[2] for u in f['agents']),24)
                    self.assertTrue(all(0<=u[0]<4096 for u in f['agents']))
    def test_guided(self):
        r=simulate(dict(case,forecast=0))
        self.assertEqual(r['nearest'],simulate(case)['risk'])
        self.assertEqual(r['nearest'][0],r['risk'][0])
        self.assertTrue(all(0<=p<=1 for p in r['prior']))
        with self.assertRaises(ValueError): simulate(dict(case,forecast=-1))
    def test_weather(self):
        normal=simulate(case)
        self.assertEqual(normal,simulate(dict(case,speed=20,weather=0)))
        rain=simulate(dict(case,weather=1))
        self.assertEqual(normal['risk'][:10],rain['risk'][:10])
        self.assertNotEqual(normal['risk'][-1]['area'],rain['risk'][-1]['area'])
        for k,v in [('weather',2),('speed',41),('speed',True)]:
            with self.assertRaises(ValueError):simulate(dict(case,**{k:v}))
    def test_targets(self):
        for f in simulate(case)['risk']:
            assigned=[i for i in f['targets'] if i is not None]
            self.assertEqual(len(set(assigned)),len(assigned))
            self.assertTrue(set(assigned)<=set(f['active']))
            for (_,cool,remaining),target in zip(f['agents'],f['targets']):
                if cool or remaining==0:self.assertIsNone(target)
    def test_calm(self):
        self.assertEqual([f['active'] for f in simulate(dict(case,speed=0))['risk']],
                         [f['active'] for f in simulate(dict(case,speed=0,wind=180))['risk']])
    def test_geography(self):
        r=simulate(dict(case,region=1,origin=2070))
        self.assertEqual(len(r['cover']),4096)
        self.assertEqual(r['terrain'][2070][0],2400)
        for h,*cover in r['cover']:
            self.assertLessEqual(sum(cover),100)
        with self.assertRaises(ValueError):simulate(dict(case,region=1,forecast=0))
        with self.assertRaises(ValueError):simulate(dict(case,region=1,origin=next(i for i,c in enumerate(r['cover']) if c[3]>=50)))
    def test_dispatch_pairs(self):
        ref=simulate(case)
        d=simulate(dict(case,pair=1))
        self.assertEqual(ref['risk'],d['nearest'])
        self.assertEqual(simulate(dict(case,pair=2))['risk'],d['risk'])
        for f in d['risk']:
            self.assertEqual(sum(f['travelled']),f['travel'])
            self.assertLessEqual(max(f['travelled']),54)
            chosen=[a for a in f['targets'] if a is not None]
            self.assertEqual(len(chosen),len(set(chosen)))
        with self.assertRaises(ValueError):simulate(dict(case,pair=3))
    def test_sponsor(self):
        from sponsor_trials import extract,base
        cases,audit=extract((base/'source.jsonl').read_text().splitlines())
        self.assertEqual(len(cases),70)
        self.assertEqual(sum(a['duplicates'] for a in audit),1)
        report=json.loads((base/'expanded_report.json').read_text())
        self.assertEqual([r['scenario'] for r in report['rows']],[s for n,s in cases])
