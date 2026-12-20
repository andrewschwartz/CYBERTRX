import unittest
from compare_drives import screen, blocks, matched
from madmax import simulate
from passing import trace, CASES


class Comparison(unittest.TestCase):
    def test_timing(self):
        events = [dict(topic='deviceMotion', valid=True, reliable=True, yaw=0., t=0.),
                  dict(topic='carState', valid=True, can=True, gear='drive', speed=20.,
                       angle=9., rate=0., blink=False, t=.1)]
        self.assertEqual(list(screen(events,.075)), [])
        row, = screen(events)
        self.assertIsNone(row['assist'])
        self.assertEqual(row['residual'],9.)
        self.assertEqual(matched([row]), [])
        with self.assertRaises(ValueError):
            list(screen(events[::-1]))

    def test_overlap(self):
        row = dict(cell=(20,1,0), residual=9., assist=True)
        off = dict(row, assist=False, residual=10.)
        for key in [(20,-1,0),(21,1,0),(20,1,1)]:
            self.assertEqual(matched([row,dict(off,cell=key)]), [])
        self.assertEqual(matched([row,off]), [(10.,9.)])

    def test_gaps(self):
        rows = [dict(t=t,residual=x) for t,x in [(0,8),(.1,10),(1,11)]]
        self.assertEqual(blocks(rows), [9,11])

    def test_combined_contact(self):
        rows = simulate('combined',2.,.45)
        self.assertEqual(rows[-1]['t'],7.95)
        self.assertLessEqual(rows[-1]['gap'],0)
        self.assertGreater(rows[-2]['gap'],0)

    def test_interrupted_moves(self):
        for case in CASES[7:]:
            rows = list(trace(case))
            self.assertEqual(rows[-1][1],'Unresolved')
            self.assertAlmostEqual(rows[-1][3],.5)
            self.assertEqual(rows[-2][1],'Move left' if case == CASES[7] else 'Return')
            self.assertIn('Coverage lost' if case == CASES[9] else 'Traffic conflict',rows[-1][2])
