import unittest,json,csv
from pathlib import Path

class TestTargeted(unittest.TestCase):
    @unittest.skipUnless(Path('reports/targeted.json').exists(),'Awaiting targeted batch')
    def test_targeted(self):
        folder=Path('data/scenarios/targeted')
        arms=json.loads((folder/'arms.json').read_text())
        design=json.loads((folder/'design.json').read_text())
        r=json.loads(Path('reports/targeted.json').read_text())
        with open('reports/targeted.csv') as f:rows=list(csv.DictReader(f))
        seeds={int(x['seed']) for x in rows}
        self.assertEqual(len(seeds),900)
        self.assertFalse(seeds.intersection(design['seeds']))
        for k,extra in arms.items():
            self.assertEqual(len(extra),0 if k=='current' else r['n'])
            self.assertFalse(seeds.intersection(s['seed'] for s,y in extra))
            if k in ('adaption','steady'):self.assertTrue(all(s['shift']==49 for s,y in extra))
            for subset in ('steady_wind','overall'):
                vals=[float(x[k+'_abs_error']) for x in rows if subset=='overall' or x['shift']=='49']
                self.assertAlmostEqual(sum(vals)/len(vals),r[subset]['metrics'][k]['mae'])
