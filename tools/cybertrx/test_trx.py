from unittest import TestCase
from types import SimpleNamespace as NS
from trx import replay, decode
from demo import demo
from madmax import simulate, CASES


class Replay(TestCase):
    def test_platform(self):
        data = list(demo())
        data[0]['platform']='RAM_HD_5TH_GEN'
        with self.assertRaises(ValueError):
            list(replay(data))
        self.assertEqual(next(replay(data[1:]))['mode'],'unknown_platform')

    def test_staleness_and_override(self):
        r=list(replay(demo()))
        self.assertEqual(r[50]['mode'],'pedal')
        self.assertIsNone(r[73]['simulated_mps2'])
        self.assertEqual(r[80]['simulated_mps2'],r[80]['observed_mps2'])
        self.assertFalse(r[90]['average_valid'])

    def test_invalid_inputs(self):
        for field, value in [('can',False),('gas',True),('speed',float('nan')),
                             ('gear','reverse'),('acc',False),('stopped',True)]:
            data=list(demo())
            data[-1][field]=value
            self.assertIsNone(list(replay(data))[-1]['simulated_mps2'])

    def test_time(self):
        with self.assertRaises(ValueError):
            list(replay(list(demo())[::-1]))

    def test_nonstock(self):
        data=list(demo())
        data[0]['opLong']=True
        self.assertTrue(all(r['mode']=='not_stock_baseline' for r in replay(data)))

    def test_adapter(self):
        for name in ('vehicleParameters','liveParameters'):
            params=NS(angleOffsetDeg=9.,angleOffsetAverageDeg=8.8,valid=False)
            ev=NS(logMonoTime=1000000000,valid=True,which=lambda:name,**{name:params})
            self.assertEqual(next(decode([ev]))['average'],8.8)

    def test_dynamics(self):
        self.assertAlmostEqual(simulate('cruise')[-1]['gap'],59.)
        self.assertLessEqual(simulate('combined')[-1]['gap'],0)
        self.assertGreater(min(r['gap'] for r in simulate('hard brake')),
                           min(r['gap'] for r in simulate('planner dropout')))
        for case in CASES:
            for row in simulate(case):
                self.assertGreaterEqual(min(row['lead'],row['ego']),0)

class OfflineScenarios(TestCase):
    def test_pass(self):
        from passing import trace, CASES
        for case in CASES:
            rows=list(trace(case))
            expected = 'Unresolved' if case in CASES[7:] else 'Follow'
            if case in (CASES[0], CASES[1], CASES[3]):
                expected = 'Complete'
            self.assertEqual(rows[-1][1], expected)
            for t,phase,reason,y,v,traffic in rows:
                for label,dx,l in traffic:
                    if abs(y-l)<.6:
                        self.assertGreater(abs(dx),6)
        self.assertEqual(list(trace(CASES[1]))[50][1],'Follow')
        self.assertEqual(list(trace(CASES[3]))[250][1],'Pass')

    def test_offset_screen(self):
        from angle import screen
        rows=[]
        for e in demo():
            if e['topic']=='carState':
                rows.append(dict(t=e['t'],topic='deviceMotion',valid=True,yaw=0,reliable=e['t']<5))
                rows.append(dict(t=e['t'],topic='selfdriveState',valid=True,offsetAlert=e['t']>=3))
            rows.append(e)
        s=screen(rows)
        self.assertEqual(s['offset_alert_onsets_s'],[3])
        self.assertEqual(s['lateral_onsets_s'],[2])
        self.assertEqual(s['raw_angle']['low_yaw_lateral_on']['n'],30)
        self.assertEqual(s['raw_angle']['low_yaw_lateral_off']['median_deg'],8)
