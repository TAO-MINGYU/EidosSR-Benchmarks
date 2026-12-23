import unittest
import math
from analyze import aggregate, wins
from benchmark.recovery import judge_gp
import numpy as np


class AnalysisTests(unittest.TestCase):
    def test_prediction_ties(self):
        self.assertFalse(wins(dict(median=0,q75=0), dict(median=1e-7,q75=1e-7)))
        self.assertTrue(wins(dict(median=.89,q75=1.09), dict(median=1,q75=1)))
        self.assertFalse(wins(dict(median=.89,q75=1.11), dict(median=1,q75=1)))
        self.assertTrue(wins(dict(median=1,q75=1), dict(median=math.inf,q75=math.inf)))

    def test_multicomponent(self):
        rows = [dict(method=m, seconds=300, task=1, seed=i, component=c,
                     applicable=True, error=.04 if c==1 else .14,
                     recovered=m=="EidosSR" or c==1)
                for m in ("EidosSR","PySR") for i in range(10) for c in range(2)]
        cases,tasks = aggregate(rows,{1:2},range(10))
        self.assertTrue(all(x["passed"] for x in cases))
        self.assertEqual([x["recoveries"] for x in tasks],[10,0])
        self.assertEqual((tasks[1]["prediction"],tasks[1]["recovery_first"]),("tie","win"))
        with self.assertRaises(ValueError):
            aggregate(rows[1:],{1:2},range(10))

    def test_protected_division(self):
        data = dict(coords={},sample_coords={},ref=np.ones(1),sample=[0],tolerance=np.ones(1)*.001)
        with np.errstate(all="ignore"):
            self.assertEqual(judge_gp("div(0.0,0.0)",data)["verdict"],"equivalent")
