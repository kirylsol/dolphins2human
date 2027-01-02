"""Small synthetic controls for H68."""

import importlib.util
import io
import sys
import unittest
from collections import Counter
from contextlib import redirect_stdout
from pathlib import Path

HAS_NUMPY = importlib.util.find_spec("numpy") is not None
if HAS_NUMPY:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
    import h68_bout_shuffle as h68
    import numpy as np


@unittest.skipUnless(HAS_NUMPY, "H68 needs NumPy")
class BoutTests(unittest.TestCase):
    def test_exclude_all_sessions_on_test_dates(self):
        rows = {"13-11-19-1221": [dict(split="test")],
                "Exp_13_Nov_2019_0915am": [dict(split="train")],
                "Exp_14_Nov_2019_0845am": [dict(split="validation")]}
        with redirect_stdout(io.StringIO()):
            self.assertEqual(list(h68.outside_test_days(rows)), ["Exp_14_Nov_2019_0845am"])
        rows["13-11-19-1221"].append(dict(split="train"))
        with self.assertRaises(ValueError):
            h68.outside_test_days(rows)

    def test_minute_edges_and_unordered_pairs(self):
        onset = np.array([0, 59.9, 60, 61, 119, 120])
        p = h68.shuffle(onset, np.random.default_rng(68), 50)
        np.testing.assert_array_equal(p[0], np.arange(6))
        np.testing.assert_array_equal(np.sort(p, axis=1), np.tile(np.arange(6), (51, 1)))
        np.testing.assert_array_equal(onset[p] // 60, np.tile(onset // 60, (51, 1)))
        self.assertGreater(len(set(p[:, 2])), 1)
        self.assertFalse(h68.movable(onset, 0, 1))
        self.assertTrue(h68.movable(onset, 1, 2))
        self.assertTrue(h68.movable(onset, 2, 4))
        self.assertFalse(h68.movable(np.array([1, 61]), 0, 1))

    def test_partners_and_span(self):
        # 11 flat renditions yield 10 anchors. Two of three far partners are
        # also flat at a different pitch. The median distance must be zero.
        times = list(range(0, 22, 2)) + [100, 120, 140, 600]
        rows, tracks = [], {}
        for i, t in enumerate(times):
            label = "NSW_1" if t == 600 else "SW_Luna"
            rows.append(dict(onset=t, offset=t + 1, duration=1, split="train",
                             index=str(i), label_name=label))
            tracks["train", str(i)] = [(k, 8000 if t < 100 else 4000) for k in range(5)]
        tracks["train", "13"] = [(k, 4000 + 500 * k) for k in range(5)]
        counts = Counter()
        n, span, (scores, composite) = h68.score_session(rows[::-1], tracks, np.random.default_rng(68), counts)
        self.assertEqual((n, span, counts["NSW"]), (10, 600, 1))
        self.assertAlmostEqual(scores[0], 0)
        self.assertAlmostEqual(composite, 0)
        self.assertIsNone(h68.score_session(rows[:-1], tracks, None, Counter())[2])
        rows[1]["label_name"] = "SW_Neo"
        self.assertEqual(h68.score_session(rows, tracks, None, Counter())[0], 9)
        tracks["train", "2"].pop()
        self.assertEqual(h68.score_session(rows, tracks, None, Counter())[0], 8)

    def test_day_weights_and_decision_boundaries(self):
        scores = {"Exp_02_Jan_2020_0900am": -1, "Exp_02_Jan_2020_1000am": -3, "13-11-19-1221": 4}
        np.testing.assert_array_equal(h68.by_day(scores), [4, -2])
        self.assertEqual(h68.verdict(9, 1, -.02, -.01, .01), "inconclusive (abstain)")
        self.assertEqual(h68.verdict(10, .7, -.02, -.01, .025), "supported")
        self.assertEqual(h68.verdict(10, .7, -.01, -.001, .026), "inconclusive")
        self.assertEqual(h68.verdict(10, .6, -.009, .01, .1), "failed (0.01 target)")
