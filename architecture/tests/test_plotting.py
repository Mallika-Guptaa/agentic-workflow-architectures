import copy
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'plotting'))
from plot_errors import ARCHITECTURES,DIFFICULTIES,validate,summarize

def fixture():
    return [dict(run_id=f'{a}-{d}-{c}-{repeat}',architecture=a,difficulty=d,case_id=c,repeat=repeat,
        cohort='test',run_kind='offline_scripted',errors=0 if c=='one' else 3,checks=3)
        for a in ARCHITECTURES for d in DIFFICULTIES for c in ('one','two') for repeat in (0,1)]

class PlotTests(unittest.TestCase):
    def test_known_means_and_bounds(self):
        result=summarize(fixture(),bootstrap=100)
        self.assertEqual(len(result),18)
        for r in result:
            self.assertEqual(r['mean_errors'],1.5)
            self.assertLessEqual(r['ci_low'],1.5);self.assertGreaterEqual(r['ci_high'],1.5)
    def test_repeats_do_not_overweight_workflows(self):
        rows=fixture()
        for a in ARCHITECTURES:
            for d in DIFFICULTIES:
                rows.append(dict(run_id=f'{a}-{d}-extra',architecture=a,difficulty=d,case_id='one',repeat=2,
                    cohort='test',run_kind='offline_scripted',errors=0,checks=3))
        self.assertTrue(all(r['mean_errors']==1.5 for r in summarize(rows,bootstrap=100)))
    def test_reject_missing_duplicate_mixed_or_invalid(self):
        variants=[fixture()[:-1],fixture()+[fixture()[0]]]
        for field,value in [('run_kind','live_llm'),('cohort','different'),('checks',4),('errors',-1),('errors',4)]:
            rows=fixture();rows[0][field]=value;variants.append(rows)
        for rows in variants:
            with self.assertRaises(ValueError): validate(rows)
    def test_single_workflow_has_no_interval(self):
        rows=[r for r in fixture() if r['case_id']=='one']
        self.assertTrue(all(r['ci_low'] is None for r in summarize(rows)))
