import unittest
import numpy as np
import pandas as pd
from phase5_evaluation import optimal_hours, read_sample, evaluate, summarize, DEFAULT, NAMES
from phase4_optimization import solve_staffing

class TestPolicyEvaluation(unittest.TestCase):
    def test_closed_form_matches_lp(self):
        for c,k,p,lo,hi in [(17,6,5,10,400),(17,6,1,10,400),(18,6,3,10,400),(0,6,0,0,400),(17,6,5,50,50)]:
            for d in [0,30,800,3500]:
                h=float(optimal_hours(d,c,k,p,lo,hi)); ref=solve_staffing(d,c,k,p,lo,hi)
                self.assertAlmostEqual(c*h+p*max(d-k*h,0),ref['objective'],places=6)
    def test_invalid_inputs(self):
        with self.assertRaises(ValueError): optimal_hours(800,17,0,5,10,400)
        with self.assertRaises(ValueError): optimal_hours(800,17,6,5,401,400)
    def test_no_actual_demand_leakage(self):
        d,_=read_sample('primary'); r=evaluate(d,DEFAULT); changed=d.copy(); changed.actual*=2; q=evaluate(changed,DEFAULT)
        np.testing.assert_allclose(r.labor_hours,q.labor_hours)
        self.assertGreater(q.uncovered_entries.sum(),r.uncovered_entries.sum())
    def test_policy_totals(self):
        d,_=read_sample('primary'); r=evaluate(d,DEFAULT); s=summarize(r)
        self.assertEqual(len(r),4*len(d)); self.assertEqual(len(s),8)
        np.testing.assert_allclose(r.covered_entries+r.uncovered_entries,r.actual_entries)
        np.testing.assert_allclose(r.labor_cost+r.shortage_penalty,r.objective)
        self.assertAlmostEqual(r[r.strategy=='Historical'].labor_hours.sum(),d.historical_labor_hours.sum())
        self.assertTrue((s.coverage.between(0,1)).all())
    def test_buffer_monotonicity(self):
        d,_=read_sample('primary'); r=evaluate(d,DEFAULT); a=r[r.strategy==NAMES[2]].labor_hours.to_numpy(); b=r[r.strategy==NAMES[3]].labor_hours.to_numpy(); self.assertTrue((b>=a).all())
    def test_strict_dates_subset(self):
        a,_=read_sample('primary'); b,_=read_sample('strict'); self.assertTrue(set(b.date)<=set(a.date))
if __name__=='__main__': unittest.main()
