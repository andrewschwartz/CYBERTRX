import unittest
import numpy as np
from steering_model import analyze,robust

class Fit(unittest.TestCase):
    def test_no_turn(self):
        with self.assertRaises(ValueError):
            robust(np.zeros(100),np.ones(100))
    def test_gain_and_bias(self):
        def events():
            for i in range(200):
                speed=6 if i<180 else 20
                yaw=(i%2-.5)*.12 if i<180 else 0.
                yield dict(topic='deviceMotion',valid=True,reliable=True,t=i,yaw=yaw)
                yield dict(topic='carState',valid=True,gear='drive',can=True,blink=False,
                    angle=9.-17*np.degrees(np.arctan(3.6855*yaw/speed)),speed=speed,t=i,rate=0.)
        a=analyze([events()])
        self.assertAlmostEqual(a['effective_ratio'],17.)
        self.assertAlmostEqual(a['intercept_deg'],9.)
        self.assertAlmostEqual(a['fit_median_residual_deg'],9.)
