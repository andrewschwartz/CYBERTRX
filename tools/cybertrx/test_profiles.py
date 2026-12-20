import unittest
from profiles import TRX, RAM, inspect, REQUIRED

def row(t, total):
    return dict(dict.fromkeys(REQUIRED, ""), route_s=str(t), avg_offset_deg="9",
                total_offset_deg=str(total), total_valid="False", avg_valid="True")

class Profiles(unittest.TestCase):
    def test_explicit_trim(self):
        self.assertEqual(inspect([row(0,9)])["profile"],RAM)
        out=inspect([row(0,9)],TRX)
        self.assertEqual(out["profile"],TRX)
        self.assertIsNone(out["calibrated_trim_parameters"])
        self.assertEqual(out["total_deg"]["median"],9)

    def test_separate_flags(self):
        out=inspect([row(i,v) for i,v in enumerate([9,-10,-8,-7.9,9])],TRX)
        self.assertEqual(out["samples"]["invalid_in_recovery_band_after_peak"],1)
        self.assertEqual(out["samples"]["average_valid_total_invalid"],5)
        self.assertNotIn("temporary_fault",out["samples"])

    def test_reject(self):
        for data in ([], [row(1,9),row(0,9)], [row(0,"nan")]):
            with self.assertRaises(ValueError):
                inspect(data,TRX)
