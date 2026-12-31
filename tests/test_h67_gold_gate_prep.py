"""H67 labeling tool: time axis of the spectrogram and record of what was reviewed.

Coverage tests need only the standard library. Axis and scorer tests need NumPy
and SciPy. Viewer tests run the page's own "core" script block in node.
"""

from __future__ import annotations

import importlib.util
import json
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

EXPERIMENTS = Path(__file__).resolve().parents[1] / "experiments"
sys.path.insert(0, str(EXPERIMENTS))
import h67_gold_gate_prep as h67  # noqa: E402

HAS_DEPS = all(importlib.util.find_spec(m) for m in ("numpy", "scipy"))
NODE = shutil.which("node")
SEGMENTS = ["a", "b", "c"]


def review(segment, stratum="mid"):
    return {"segment": segment, "stratum": stratum, "annotator": "x"}


def viewer(js: str, **data):
    """Run js after the viewer's core block and return what it passes to out()."""
    html = (EXPERIMENTS / "h67-annotate.html").read_text(encoding="utf-8")
    core = re.search(r'<script id="core">(.*?)</script>', html, re.S).group(1)
    code = f"{core}\nconst D={json.dumps(data)};\nconst out=v=>console.log(JSON.stringify(v));\n{js}"
    run = subprocess.run([NODE, "-"], input=code, capture_output=True, text=True, check=True)
    return json.loads(run.stdout)


class CoverageTests(unittest.TestCase):
    def test_reviewed_without_marks_is_not_the_same_as_unreviewed(self):
        full = {"reviews": [review(s) for s in SEGMENTS], "marks": []}
        self.assertEqual(h67.coverage_problems(full, SEGMENTS), [])
        partial = {"reviews": [review("a"), review("b")], "marks": []}
        self.assertEqual(h67.coverage_problems(partial, SEGMENTS), ["1 sample segments not reviewed: c"])

    def test_old_exports_and_bad_reviews_are_incomplete(self):
        reviews = [review(s) for s in SEGMENTS]
        cases = [
            ([], SEGMENTS),  # mark-only export, no marks
            ([{"segment": "a", "onset": 0, "offset": 1, "type": "unknown"}], SEGMENTS),
            ({"marks": []}, SEGMENTS),
            ({"reviews": reviews, "marks": []}, None),
            ({"reviews": reviews + [review("a")], "marks": []}, SEGMENTS),
            ({"reviews": reviews[:2] + [review("c", None)], "marks": []}, SEGMENTS),
            ({"reviews": reviews[:2] + [dict(review("c"), annotator="")], "marks": []}, SEGMENTS),
            ({"reviews": reviews, "marks": [{"segment": "z"}]}, SEGMENTS),
        ]
        for gold, segments in cases:
            with self.subTest(gold=gold, segments=segments):
                result = h67.score(gold, [], segments)
                self.assertEqual(result["status"], "incomplete")
                self.assertFalse(result["gate"]["pass"])
                self.assertEqual(len(result["problems"]), 1)


@unittest.skipUnless(HAS_DEPS, "H67 scoring needs numpy and scipy")
class ScoreTests(unittest.TestCase):
    def gold(self):
        marks = [{"segment": "a" if i < 10 else "b", "onset": 3.0 * i, "offset": 3.0 * i + 1,
                  "type": "SW_Neo", "snr": float(i)} for i in range(20)]
        return {"reviews": [review("a", "overlap"), review("b"), review("c", "quiet")], "marks": marks}

    def test_complete_gold_can_pass_and_fail(self):
        gold = self.gold()
        self.assertEqual(h67.score(gold, gold["marks"], SEGMENTS)["status"], "pass")
        self.assertEqual(h67.score(gold, gold["marks"][:10], SEGMENTS)["status"], "fail")

    def test_missing_snr_never_passes(self):
        for snr in (None, float("nan")):
            gold = self.gold()
            gold["marks"][4]["snr"] = snr
            result = h67.score(gold, gold["marks"], SEGMENTS)
            self.assertEqual(result["status"], "incomplete")
            self.assertFalse(result["gate"]["pass"])
        del gold["marks"][4]["snr"]
        self.assertEqual(h67.score(gold, gold["marks"], SEGMENTS)["status"], "incomplete")
        gold["marks"][4]["uncertain"] = True  # excluded from the gate, so no SNR needed
        props = [m for m in gold["marks"] if not m.get("uncertain")]
        self.assertEqual(h67.score(gold, props, SEGMENTS)["status"], "pass")

    def test_too_few_events_for_snr_terciles_never_passes(self):
        gold = self.gold()
        gold["marks"] = gold["marks"][6:14]
        self.assertEqual(h67.score(gold, gold["marks"], SEGMENTS)["status"], "incomplete")

    def test_low_snr_recall_is_reported(self):
        gold = self.gold()
        self.assertFalse(h67.score(gold, gold["marks"][3:], SEGMENTS)["low_snr_recall_ok"])
        self.assertTrue(h67.score(gold, gold["marks"], SEGMENTS)["low_snr_recall_ok"])


@unittest.skipUnless(HAS_DEPS, "H67 spectrograms need numpy and scipy")
class AxisTests(unittest.TestCase):
    def spec(self, duration, clicks=(), tone=None):
        import numpy as np

        x = np.random.default_rng(1).normal(0, 1e-4, round(duration * h67.SR)).astype("float32")
        for t in clicks:
            x[round(t * h67.SR)] += 1.0
        if tone:
            f, a, b = tone
            t = np.arange(round(a * h67.SR), round(b * h67.SR)) / h67.SR
            x[round(a * h67.SR):round(b * h67.SR)] += 1e-3 * np.sin(2 * np.pi * f * t)
        d = h67.spec_image(x)
        return d, np.array(d["px"]).reshape(d["h"], d["w"])

    def lit_time(self, d, px, near):
        """Center of the brightest columns within 0.1 s of a time, on the viewer's axis."""
        import numpy as np

        t = d["t_start"] + (np.arange(d["w"]) + 0.5) / d["w"] * (d["t_end"] - d["t_start"])
        level = np.where(abs(t - near) < 0.1, px.mean(0), 0)
        return t[level > level.max() * 0.7].mean()

    def test_clicks_are_shown_at_the_right_time_up_to_the_end(self):
        # 11.6 s is gold-002: the earlier version ended near 7.5 s of audio.
        # 5.2, 8.0 and 135.6 s are the shortest, median and longest in the sample.
        for duration in (5.2, 8.0, 11.6, 135.6):
            clicks = (0.1, duration / 2, duration * 0.8, duration - 0.1)
            d, px = self.spec(duration, clicks)
            for t in clicks:
                with self.subTest(duration=duration, click=t):
                    self.assertLess(abs(self.lit_time(d, px, t) - t), 0.011)

    def test_tone_near_the_end_has_the_right_time_and_frequency(self):
        import numpy as np

        for f in (5000.0, 23500.0):  # the earlier version dropped everything above 22.5 kHz
            d, px = self.spec(11.6, tone=(f, 10.5, 11.2))
            level = px[:, d["w"] * 92 // 100:d["w"] * 95 // 100].mean(1)  # during the tone
            row = round(np.flatnonzero(level > 250).mean())
            self.assertLess(abs((1 - (row + 0.5) / d["h"]) * d["fmax"] - f), 200)
            hot = px[row] == 255
            on = np.flatnonzero(hot[:-2] & hot[1:-1] & hot[2:])  # skip single noisy columns
            width = (d["t_end"] - d["t_start"]) / d["w"]
            self.assertLess(abs(d["t_start"] + on[0] * width - 10.5), 0.03)
            self.assertLess(abs(d["t_start"] + (on[-1] + 3) * width - 11.2), 0.03)

    def test_every_frame_has_a_column_for_all_sample_lengths(self):
        import numpy as np

        # Lengths in the sample are multiples of 0.4 s; four in five are under 15 s.
        # The viewer test below covers every multiple up to 135.6 s.
        for duration in np.arange(5.2, 20.1, 0.4).tolist() + [40.8, 65.6, 135.6]:
            n = round(duration * h67.SR)
            frames = (n - h67.NFFT) // h67.HOP + 1
            d = h67.spec_image(np.zeros(n, "float32"))
            self.assertEqual((d["w"], d["h"], len(d["px"])), (frames, h67.ROWS, frames * h67.ROWS))
            self.assertAlmostEqual(d["duration"], n / h67.SR)
            centers = (np.array([0, frames - 1]) * h67.HOP + h67.NFFT / 2) / h67.SR
            width = (d["t_end"] - d["t_start"]) / d["w"]
            shown = d["t_start"] + (np.array([0, frames - 1]) + 0.5) * width
            np.testing.assert_allclose(shown, centers, atol=1e-6)

    def test_source_rate_is_respected(self):
        import numpy as np

        for sr in (96000, 48000, 44100, 192000, 64000):
            x = np.zeros(sr * 6, "float32")
            x[sr * 5] = 1.0
            y = h67.to_48k(x, sr)
            self.assertEqual(len(y), 6 * h67.SR)
            self.assertLess(abs(int(abs(y).argmax()) / h67.SR - 5), 0.001)


@unittest.skipUnless(NODE, "The viewer check needs node")
class ViewerTests(unittest.TestCase):
    AXIS = {"w": 2, "h": 1, "px": [0, 0], "duration": 11.6, "t_start": 0.016, "t_end": 11.579}

    def test_pixel_and_time_mapping_for_all_sample_lengths(self):
        durations = [round(5.2 + 0.4 * i, 1) for i in range(327)]  # to 135.6 s
        worst = viewer("""
let e=0,px=0;
for(const T of D.durations){
 const n=Math.floor((Math.round(T*48000)-2048)/512)+1,h=256/48000,
  a=readAxis({w:n,h:1,px:Array(n).fill(0),duration:T,t_start:1024/48000-h,
   t_end:(1024+(n-1)*512)/48000+h}),W=canvasWidth(a),[x0,x1]=imageSpan(W,a);
 px=Math.max(px,T/W);
 for(let k=0;k<n;k++){const x=x0+(k+.5)/n*(x1-x0);
  e=Math.max(e,Math.abs(xToTime(x,W,a)-(1024+k*512)/48000));}
 e=Math.max(e,Math.abs(xToTime(timeToX(T*.9,W,a),W,a)-T*.9));}
out([e,px]);""", durations=durations)
        self.assertLess(worst[0], 1e-6)
        self.assertLessEqual(worst[1], 0.0100001)  # seconds per canvas pixel

    def test_spec_without_axis_is_refused(self):
        self.assertEqual(viewer("out(readAxis(D.d))", d=self.AXIS),
                         {k: self.AXIS[k] for k in ("duration", "t_start", "t_end")})
        for key in ("duration", "t_start", "t_end"):
            old = {k: v for k, v in self.AXIS.items() if k != key}
            self.assertIsNone(viewer("out(readAxis(D.d))", d=old))
        self.assertIsNone(viewer("out(readAxis(D.d))", d={"w": 2, "h": 1, "fmax": 24000, "px": [0, 0]}))

    def test_export_records_zero_mark_reviews_and_scorer_reads_it(self):
        reviews = {s: {"stratum": "quiet", "annotator": "x"} for s in ("a", "b")}
        marks = [{"segment": "a", "onset": 1, "offset": 2, "type": "unknown", "uncertain": False, "annotator": "x"}]
        got = viewer("const d=exportData(D.sample,D.reviews,D.marks,'x');out([d,exportCsv(d)])",
                     sample=SEGMENTS, reviews=reviews, marks=marks)
        self.assertEqual([r["segment"] for r in got[0]["reviews"]], ["a", "b"])
        self.assertEqual(got[0]["marks"][0]["stratum"], "quiet")
        self.assertEqual(h67.coverage_problems(got[0], SEGMENTS), ["1 sample segments not reviewed: c"])
        self.assertIn("review,b,,,,,quiet,x", got[1])

    def test_adjudication_reports_coverage(self):
        def export(reviewed, onsets=(), stratum="mid"):
            return {"format": "h67-export-2", "annotator": "x", "sample": SEGMENTS,
                    "reviews": [review(s, stratum) for s in reviewed],
                    "marks": [{"segment": s, "onset": t, "offset": t + 1, "type": "unknown"} for s, t in onsets]}

        def compare(a, b):
            return viewer("out(compareExports(D.a,D.b))", a=a, b=b)

        full = export(SEGMENTS, [("a", 1.0)])
        self.assertEqual(compare(full, full), ["3 of 3 segments reviewed by both", "no disagreements"])
        partial = compare(full, export(["b"]))
        self.assertEqual(partial[0], "1 of 3 segments reviewed by both")
        self.assertIn("not compared a: B has not reviewed it", partial)
        self.assertFalse([line for line in partial if line.startswith(("A only", "no disag"))])
        self.assertTrue(any(line.startswith("A only") for line in compare(full, export(SEGMENTS))))
        self.assertIn("stratum a A mid B quiet", compare(export(["a"]), export(["a"], stratum="quiet")))
        self.assertIn("mark-only export", compare([], full)[0])
        self.assertEqual(len(compare([], full)), 1)


if __name__ == "__main__":
    unittest.main()
