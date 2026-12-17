import unittest
from math import pi

from frequency_sweep import PHASES, FREQUENCIES, capture, study
from power_quality import analyze


class FrequencyStudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = {(r["frequency_hz"], r["true_thd_pct"]): r for r in study()}

    def test_design_covers_two_cases_and_twelve_phases_at_each_frequency(self):
        self.assertEqual(len(self.rows), 2 * len(FREQUENCIES))
        self.assertTrue(all(r["phase_cases"] == PHASES for r in self.rows.values()))

    def test_nominal_returns_input_truth_for_every_phase(self):
        for truth in (0, 12):
            for key in ("a_thd_min_pct", "a_thd_max_pct"):
                self.assertAlmostEqual(self.rows[60, truth][key], truth, places=9)
            self.assertAlmostEqual(self.rows[60, truth]["negative_sequence_max_pct"], 0, places=9)

    def test_apparent_distortion_of_clean_57_hz_input_depends_on_start_phase(self):
        row = self.rows[57, 0]
        self.assertGreater(row["a_thd_max_pct"], row["a_thd_min_pct"])
        self.assertGreater(row["windows_harmonic_flag"], 0)
        self.assertGreater(row["windows_unbalance_flag"], 0)

    def test_fifth_truth_is_balanced_in_nominal_capture(self):
        row = analyze(capture(60, pi / 7, .12))[0]
        self.assertAlmostEqual(row["a_pu"], (1+.12**2)**.5)
