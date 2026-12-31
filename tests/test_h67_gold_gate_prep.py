"""H67 labeling tool: time axis of the spectrogram and record of what was reviewed.

Coverage tests need only the standard library. Axis and scorer tests need NumPy
and SciPy. Viewer tests run the page's own scripts in node, with a stand-in for
the page elements where the buttons are tested.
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
MANIFEST = {"n_segments": 3, "segments": [
    {"id": s, "shard": "x.parquet", "row": i, "sha": f"é{i}", "duration": 60.0, "wav": s, "spec": s + ".json"}
    for i, s in enumerate(SEGMENTS)]}


def review(segment, stratum="mid"):
    return {"segment": segment, "stratum": stratum, "annotator": "x"}


def gold_file(marks=(), reviews=None):
    return {"manifest": h67.manifest_id(MANIFEST), "sample": SEGMENTS, "marks": list(marks),
            "reviews": [review(s) for s in SEGMENTS] if reviews is None else reviews}


# Page elements as plain objects. D.m is the manifest, D.files what the server has.
PAGE = """
const el=()=>({value:'',style:{},options:[],click(){},pause(){this.played=null;},play(){this.played=this.currentTime;},
 removeAttribute(){},getBoundingClientRect:()=>({left:0,width:1000}),getContext:()=>new Proxy({},
 {get:(_,k)=>k==='createImageData'?()=>({data:new Uint8Array(9e4)}):()=>{},set:()=>true})});
for(const id of D.ids)globalThis[id]=el();
Object.defineProperty(au,'src',{set(u){setTimeout(()=>this.onloadedmetadata());}});
globalThis.document={createElement:el,getElementById:id=>globalThis[id]};
globalThis.said=[];globalThis.yes=true;globalThis.saves=0;
globalThis.alert=t=>said.push(t);globalThis.confirm=t=>{said.push(t);return yes;};
URL.createObjectURL=()=>{saves++;return '';};URL.revokeObjectURL=()=>{};
globalThis.fetch=async u=>({ok:u in D.files,json:async()=>D.files[u],blob:async()=>{au.duration=D.files[u];}});
const wait=()=>new Promise(r=>setTimeout(r,20));
const go=async i=>{seg.value=i;seg.onchange();await wait();};
const draw=(a,b)=>{spec.onmousedown({clientX:a});spec.onmouseup({clientX:b});};
"""


def page(js: str, manifest=MANIFEST, files=None, **data):
    """Load the manifest in the whole page as annotator x, then run js."""
    html = (EXPERIMENTS / "h67-annotate.html").read_text(encoding="utf-8")
    script = html.rsplit("<script>", 1)[1].split("</script>")[0]
    axis = {"w": 2, "h": 1, "px": [0, 0], "duration": 60, "t_start": 0.016, "t_end": 59.98}
    served = {k: v for s in SEGMENTS for k, v in ((s, 60), (s + ".json", axis))}
    return viewer(f"{PAGE}{script}\n(async()=>{{who.value='x';who.onchange();await setMan(D.m);await wait();\n{js}\n}})();",
                  m=manifest, files={**served, **(files or {})}, ids=re.findall(r'id="(\w+)"', html), **data)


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
            [],  # mark-only export, no marks
            [{"segment": "a", "onset": 0, "offset": 1, "type": "unknown"}],
            {"marks": []},
            gold_file(reviews=reviews + [review("a")]),
            gold_file(reviews=reviews[:2] + [review("c", None)]),
            gold_file(reviews=reviews[:2] + [dict(review("c"), annotator="")]),
            gold_file([{"segment": "z"}]),
        ]
        for gold in cases:
            with self.subTest(gold=gold):
                result = h67.score(gold, [], MANIFEST)
                self.assertEqual(result["status"], "incomplete")
                self.assertFalse(result["gate"]["pass"])
                self.assertEqual(len(result["problems"]), 1)
        self.assertEqual(h67.score(gold_file(), [], dict(MANIFEST, segments=[], n_segments=0))["status"], "incomplete")

    def test_files_that_do_not_belong_together_are_incomplete(self):
        mark = {"segment": "a", "onset": 1.0, "offset": 2.0, "type": "unknown", "snr": 1.0}
        rows = MANIFEST["segments"]
        self.assertEqual(h67.input_problems(gold_file([mark]), [dict(mark, offset=60.0004)], MANIFEST), [])
        cases = [
            (gold_file([mark]), [], dict(MANIFEST, n_segments=4)),
            (dict(gold_file(), manifest=None), [], MANIFEST),
            (dict(gold_file(), sample=SEGMENTS + ["d"]), [], MANIFEST),
            (gold_file(), [dict(mark, segment="z")], MANIFEST),
        ]
        cases += [(gold_file([dict(mark, **bad)]), [], MANIFEST) for bad in (
            {"offset": 61.0}, {"onset": -1.0}, {"onset": 3.0}, {"onset": None}, {"onset": True},
            {"offset": float("nan")}, {"uncertain": "false"}, {"uncertain": None})]
        for twin in (dict(rows[2], id="b"), dict(rows[2], row=1)):
            man = {"n_segments": 3, "segments": rows[:2] + [twin]}
            cases.append((dict(gold_file(), manifest=h67.manifest_id(man), sample=[s["id"] for s in man["segments"]],
                               reviews=[review(s) for s in {s["id"] for s in man["segments"]}]), [], man))
        for gold, props, man in cases:
            with self.subTest(gold=gold, props=props, man=man):
                result = h67.score(gold, props, man)
                self.assertEqual((result["status"], len(result["problems"])), ("incomplete", 1))
                self.assertFalse(result["gate"]["pass"])


@unittest.skipUnless(HAS_DEPS, "H67 scoring needs numpy and scipy")
class ScoreTests(unittest.TestCase):
    def gold(self):
        marks = [{"segment": "a" if i < 10 else "b", "onset": 3.0 * i, "offset": 3.0 * i + 1,
                  "type": "SW_Neo", "snr": float(i)} for i in range(20)]
        return gold_file(marks, [review("a", "overlap"), review("b"), review("c", "quiet")])

    def test_complete_gold_can_pass_and_fail(self):
        gold = self.gold()
        self.assertEqual(h67.score(gold, gold["marks"], MANIFEST)["status"], "pass")
        self.assertEqual(h67.score(gold, gold["marks"][:10], MANIFEST)["status"], "fail")

    def test_missing_snr_never_passes(self):
        for snr in (None, float("nan"), False, "3"):
            gold = self.gold()
            gold["marks"][4]["snr"] = snr
            result = h67.score(gold, gold["marks"], MANIFEST)
            self.assertEqual(result["status"], "incomplete")
            self.assertFalse(result["gate"]["pass"])
        del gold["marks"][4]["snr"]
        self.assertEqual(h67.score(gold, gold["marks"], MANIFEST)["status"], "incomplete")
        gold["marks"][4]["uncertain"] = True  # excluded from the gate, so no SNR needed
        props = [m for m in gold["marks"] if not m.get("uncertain")]
        result = h67.score(gold, props, MANIFEST)
        self.assertEqual((result["status"], result["n_uncertain"]), ("pass", 1))

    def test_too_few_events_for_snr_terciles_never_passes(self):
        gold = self.gold()
        gold["marks"] = gold["marks"][6:14]
        self.assertEqual(h67.score(gold, gold["marks"], MANIFEST)["status"], "incomplete")

    def test_low_snr_recall_is_reported(self):
        gold = self.gold()
        self.assertFalse(h67.score(gold, gold["marks"][3:], MANIFEST)["low_snr_recall_ok"])
        self.assertTrue(h67.score(gold, gold["marks"], MANIFEST)["low_snr_recall_ok"])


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
        got = viewer("const d=exportData('id',D.sample,D.reviews,D.marks,'x');out([d,exportCsv(d)])",
                     sample=SEGMENTS, reviews=reviews, marks=marks)
        self.assertEqual([r["segment"] for r in got[0]["reviews"]], ["a", "b"])
        self.assertEqual(got[0]["marks"][0]["stratum"], "quiet")
        self.assertEqual(h67.coverage_problems(got[0], SEGMENTS), ["1 sample segments not reviewed: c"])
        self.assertIn("review,b,,,,,quiet,x", got[1])

    def test_adjudication_reports_coverage(self):
        def export(reviewed, onsets=(), stratum="mid", by="y"):
            return {"format": "h67-export-2", "manifest": "id", "annotator": by, "sample": SEGMENTS,
                    "reviews": [review(s, stratum) for s in reviewed],
                    "marks": [{"segment": s, "onset": t, "offset": t + 1, "type": "unknown"} for s, t in onsets]}

        def compare(a, b):
            return viewer("out(compareExports(D.a,D.b))", a=a, b=b)

        full = export(SEGMENTS, [("a", 1.0)], by="x")
        self.assertIn("same annotator", compare(full, full)[0])
        self.assertIn("different samples", compare(full, dict(full, annotator="y", manifest="other"))[0])
        self.assertEqual(compare(full, dict(full, annotator="y")), ["3 of 3 segments reviewed by both", "no disagreements"])
        partial = compare(full, export(["b"]))
        self.assertEqual(partial[0], "1 of 3 segments reviewed by both")
        self.assertIn("not compared a: B has not reviewed it", partial)
        self.assertFalse([line for line in partial if line.startswith(("A only", "no disag"))])
        self.assertTrue(any(line.startswith("A only") for line in compare(full, export(SEGMENTS))))
        self.assertIn("stratum a A mid B quiet", compare(export(["a"], by="x"), export(["a"], stratum="quiet")))
        self.assertIn("mark-only export", compare([], full)[0])
        self.assertEqual(len(compare([], full)), 1)

    def test_new_sample_or_annotator_starts_a_clean_session(self):
        other = dict(MANIFEST, segments=[dict(s, row=s["row"] + 5) for s in MANIFEST["segments"]])
        got = page("""
const work=()=>{draw(100,200);add.onclick();stratum.value='mid';review.onclick();};
const state=()=>[by,marks.length,Object.keys(reviews).length,result().manifest];
work();const all=[state()];
yes=false;who.value='y';who.onchange();await setMan(D.other);all.push(state());
yes=true;who.value='y';who.onchange();await wait();all.push(state());
work();await setMan(D.other);await wait();all.push(state());out([all,said.length]);""", other=other)
        first, second = h67.manifest_id(MANIFEST), h67.manifest_id(other)
        self.assertEqual(got, [[["x", 1, 1, first], ["x", 1, 1, first], ["y", 0, 0, first], ["y", 0, 0, second]], 4])

    def test_marking_is_off_unless_spectrogram_and_audio_fit(self):
        js = "draw(100,200);stratum.value='mid';review.onclick();out([!!pending,!!reviews.a,specmsg.textContent])"
        self.assertEqual(page(js.replace("review.on", "add.onclick();review.on")), [False, True, ""])
        old = {"w": 1, "h": 1, "px": [0]}
        short = {"w": 1, "h": 1, "px": [0], "duration": 11.6, "t_start": 0.016, "t_end": 11.58}
        no_px = {k: v for k, v in dict(short, duration=60).items() if k != "px"}
        for files in ({"a.json": old}, {"a.json": short}, {"a.json": no_px}, {"a.json": None}, {"a": 11.6}):
            with self.subTest(files=files):
                pending, reviewed, message = page(js, files=files)
                self.assertFalse(pending or reviewed)
                self.assertIn("Marking is off", message)
        missing = dict(MANIFEST, segments=[dict(MANIFEST["segments"][0], wav="none")])
        self.assertEqual(page(js, manifest=missing), [False, False, "Could not load the audio. Marking is off."])

    def test_open_mark_blocks_export_and_segment_change(self):
        got = page("""
draw(100,200);expj.onclick();expc.onclick();await go(1);const a=[saves,cur().id,!!pending];
add.onclick();expj.onclick();await go(1);out([a,saves,cur().id,marks.length]);""")
        self.assertEqual(got[0][1:], ["a", True])
        self.assertEqual(got[1] - got[0][0], 2)  # the export and the audio of segment b
        self.assertEqual(got[2:], ["b", 1])

    def test_play_last_mark_uses_the_current_segment(self):
        self.assertEqual(page("""
draw(100,101);draw(100,200);add.onclick();await go(1);playmark.onclick();const none=au.played;
draw(500,600);add.onclick();await go(0);playmark.onclick();out([none,au.played]);clearTimeout(playTimer);"""), [None, 6])


if __name__ == "__main__":
    unittest.main()
