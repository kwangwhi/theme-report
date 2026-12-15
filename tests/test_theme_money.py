import unittest
from scripts.theme_money import aggregate, build, metrics

class ThemeMoneyTests(unittest.TestCase):
    def setUp(self):
        self.rows={"A":dict(code="A",value=100000000,rate=10,market="KOSPI"),
                   "B":dict(code="B",value=300000000,rate=-2,market="KOSDAQ")}
    def test_duplicate_and_weight(self):
        r=aggregate([["A","a"],["A","a"],["B","b"]],self.rows)
        self.assertEqual(r["total"],2)
        self.assertEqual(r["value"],400000000)
        self.assertEqual(r["up_pct"],50)
        self.assertEqual(r["weighted_rate"],1)
    def test_missing(self):
        r=aggregate([["A","a"],["C","c"]],self.rows)
        self.assertIsNone(r["value"])
        self.assertEqual(r["observed_value"],100000000)
        self.assertEqual(r["missing"],["C"])
    def test_category_overlap(self):
        m={"categories":[{"name":"x","themes":[{"name":"a","stocks":[["A","a"]]},{"name":"b","stocks":[["A","a"],["B","b"]]}]}]}
        self.assertEqual(build(m,self.rows)[-1]["value"],400000000)
    def test_history(self):
        r={"value":200,"weighted_rate":2}
        metrics(r,[{"value":100,"weighted_rate":2}]*60)
        self.assertEqual(r["value_change_pct"],100)
        self.assertEqual(r["value_ratio_20"],2)
        self.assertAlmostEqual(r["return_60"],(1.02**60-1)*100)
    def test_short_history(self):
        r={"value":200,"weighted_rate":2}
        metrics(r,[])
        self.assertIsNone(r["return_5"])
        self.assertIsNone(r["value_ratio_5"])
if __name__=="__main__":
    unittest.main()
