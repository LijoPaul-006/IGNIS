import csv,json,unittest
from pathlib import Path

class TestTuning(unittest.TestCase):
    def test_holdout(self):
        load=lambda name:json.loads(Path('reports/'+name+'.json').read_text())
        val=load('tune_validation')
        hold=load('tune_holdout')
        self.assertEqual(val['train'],hold['train'])
        seeds=lambda rows:{s['seed'] for s,y in rows}
        seen=seeds(val['rows'])
        self.assertEqual(len(seen),500)
        for k,train in val['train'].items():
            self.assertEqual(len(train),256)
            self.assertTrue(seeds(train).isdisjoint(seeds(val['rows'])))
            seen.update(seeds(train))
            scores=load('tune_selection')[k]
            self.assertEqual(len(scores),24)
            self.assertEqual(scores[0]['mae'],min(x['mae'] for x in scores))
        self.assertTrue(seeds(hold['rows']).isdisjoint(seen))
        with open('reports/tune_predictions.csv') as f:rows=list(csv.DictReader(f))
        self.assertEqual(len(rows),1200)
        self.assertEqual({int(x['seed']) for x in rows},seeds(hold['rows']))
        for subset,metrics in load('tune').items():
            sample=[r for r in rows if subset=='overall' or r['shift']=='49']
            self.assertEqual(len(sample),metrics['n'])
            for model,m in metrics.items():
                if model!='n':
                    self.assertAlmostEqual(sum(abs(float(r[model])-float(r['area'])) for r in sample)/len(sample),m['mae'])
