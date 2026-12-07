import unittest
from phase4_optimization import solve_staffing
class TestLP(unittest.TestCase):
    def test_cover(self):
        a=solve_staffing(800,17,6,5,30,250); self.assertAlmostEqual(a['hours'],800/6); self.assertAlmostEqual(a['shortage'],0)
    def test_low_penalty(self):
        a=solve_staffing(800,17,6,1,30,250); self.assertAlmostEqual(a['hours'],30); self.assertAlmostEqual(a['shortage'],620)
    def test_maximum(self):
        a=solve_staffing(800,17,6,5,30,100); self.assertAlmostEqual(a['hours'],100); self.assertAlmostEqual(a['shortage'],200)
    def test_minimum(self):
        a=solve_staffing(10,17,6,5,30,100); self.assertAlmostEqual(a['hours'],30)
    def test_bad_bounds(self):
        with self.assertRaises(ValueError):solve_staffing(100,17,6,5,200,100)
    def test_break_even(self):
        a=solve_staffing(800,18,6,3,30,250); self.assertAlmostEqual(a['objective'],2400)
if __name__=='__main__':unittest.main()
