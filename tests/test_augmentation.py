import csv,json,unittest
from pathlib import Path
class TestExperiment(unittest.TestCase):
    def test_metrics(self):
        r=json.loads(Path('reports/augmentation.json').read_text())
        with open('reports/area_trials.csv') as f: rows=list(csv.DictReader(f))
        seeds={int(s['seed']) for s in rows}
        self.assertEqual(len(seeds),r['test'])
        d=json.loads(Path('data/scenarios/adaption-first/expanded_report.json').read_text())
        self.assertEqual(d['dataset'],r['dataset'])
        self.assertFalse(seeds.intersection(s['scenario']['seed'] for s in d['rows']))
        for name,stats in r['models'].items():
            errors=[abs(float(s[name])-float(s['actual_ha'])) for s in rows]
            self.assertAlmostEqual(sum(errors)/len(rows),stats['mae'])
            self.assertAlmostEqual((sum(x*x for x in errors)/len(rows))**.5,stats['rmse'])
