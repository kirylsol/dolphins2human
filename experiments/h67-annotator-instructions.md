# H67 annotator instructions

**Regenerate files made before 2026-12-31.** The first version of the
tool dropped the end of 376 of the 639 segments (up to 49% of one) and
stretched the rest over the full duration, so marks could land at the
wrong time. Run the `sample` phase again and redo any marks made on the
old spectrograms. The tool now refuses old spectrogram files.

**Do not start annotating yet.** The sample overlaps H66 development
recordings and is short of independent audio. See the
[listening audit](h66-listening-audit.md#protect-the-independent-test).

Serve the gold folder (outside repo) and open the tool:

```sh
cd $H67_DIR && cp /path/to/experiments/h67-annotate.html . && \
  python3 -m http.server 8765
# open http://localhost:8765/h67-annotate.html, Load manifest
```

Rules (both annotators, independently, blind):
1. Mark **every** whistle: drag onset→offset on the spectrogram,
   listen to confirm. Overlapping whistles get separate marks.
   Long segments scroll sideways. A yellow mark is still open: add it, or
   drop it with a single click, before you export or change segment. A new
   drag replaces it. Release the mouse on the spectrogram.
2. Type: signature/NSW type only if confident; else `unknown`.
   Never force a type. Tick `uncertain` for doubtful events
   (excluded from gate, counted).
3. When a segment is finished, **including one with no whistles**,
   confirm its stratum and press "Segment reviewed". A segment without
   this record counts as not reviewed. Changing its marks or stratum
   withdraws the record, so press it again. Stratum: `overlap` if whistles overlap for much of
   the segment, `quiet` if little/no whistling, else `mid`.
   This confirms true overlap/quiet minutes for the H60 quotas.
4. Do not look at detector proposals, the other annotator's marks,
   or segment year/hydrophone/stratum-proxy before finishing.
5. Enter your annotator id first. Changing it, or loading a manifest,
   clears the page after a warning. Export JSON once every segment is
   reviewed; the page keeps nothing after a reload and cannot load an
   export back. Adjudication
   compares the two exports in the diff view, which also lists
   segments that one or both did not review, and resolves
   disagreements by joint listening. The adjudicated file is the gold
   set. It keeps the export format: one `reviews` record per sample
   segment with the agreed stratum and an annotator, plus `marks`, and the
   `manifest` and `sample` values of the two exports, unchanged.
6. Before scoring, every mark that is not `uncertain` needs a numeric
   `snr`, for the H60 low-SNR check. No tool here measures it yet; the
   scorer reports "incomplete" without it.

Effort estimate: 2.02 h audio, 639 short segments, expected ~300-500 events at
147-309 detections/h (H65/H66). At 1-2 min per audio-minute
(listen + mark + type), 2-4 h per annotator plus segment-switching overhead for a first pass,
plus ~1 h adjudication. Training/calibration on 10 expert-labeled
clips first: ~30 min. Total ~6-11 person-hours, vs H65 estimate
16-32 (that assumed 4-8x realtime; tool + segment units cut it).
Uncertainty: overlap-dense segments may run 3x realtime; budget
a full day per annotator worst case.
