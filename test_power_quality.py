import unittest
from power_quality import analyze, demo, events


class CaptureTests(unittest.TestCase):
    def test_balanced_nominal(self):
        r=analyze(demo(3))[0]
        self.assertAlmostEqual(r["a_pu"],1)
        self.assertAlmostEqual(r["negative_sequence_pct"],0)
        self.assertEqual(r["flags"],"")

    def test_golden_sag_and_harmonic_intervals(self):
        r=analyze(demo())
        self.assertIn(("SAG",8,17),events(r))
        self.assertIn(("UNBALANCE",8,17),events(r))
        self.assertIn(("HARMONICS",25,32),events(r))
        self.assertAlmostEqual(r[11]["a_pu"],.65)
        self.assertAlmostEqual(r[11]["negative_sequence_pct"],100*.35/2.65)
        self.assertAlmostEqual(r[26]["thd_a_pct"],12.)

    def test_missing_timestamp_rejected(self):
        samples=demo(3)
        samples[5]=samples[4]
        with self.assertRaisesRegex(ValueError,"timestamp"):
            analyze(samples)

    def test_zero_fundamental_has_no_thd(self):
        self.assertIsNone(analyze([(t,0,0,0) for t,*_ in demo(2)])[0]["thd_a_pct"])

    def test_single_window_flag_not_published_as_event(self):
        self.assertEqual(events([{"flags":"SAG"},{"flags":""}]),[])
