import unittest
from baseline import FOLLOW_SECONDS, TEST_GAPS
from passing import trace, CASES

class Scenarios(unittest.TestCase):
    def test_reference(self):
        self.assertEqual([FOLLOW_SECONDS[k] for k in ('relaxed','standard','aggressive')],[1.45,1.45,1.25])
        self.assertEqual(len(TEST_GAPS), 5)

    def test_hold_throughout(self):
        for i in (2,4,5,6):
            with self.subTest(CASES[i]):
                self.assertEqual({r[1] for r in trace(CASES[i])}, {'Follow'})

    def test_pass_sequence(self):
        for i in (0,1,3):
            rows=list(trace(CASES[i]))
            phases=[r[1] for j,r in enumerate(rows) if not j or r[1]!=rows[j-1][1]]
            self.assertEqual(phases,['Follow','Move left','Pass','Return','Complete'])
            self.assertEqual(rows[-1][3],0)
            self.assertLess(rows[-1][5][0][1],0)

    def test_closing_traffic_delays_pass(self):
        first=lambda i: next(r[0] for r in trace(CASES[i]) if r[1]=='Move left')
        self.assertGreater(first(1),first(0))
