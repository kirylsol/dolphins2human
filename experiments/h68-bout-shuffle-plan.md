# H68 · Does the next rendition resemble this one beyond local drift?

2027-01-02 · [NEW-bout-repetition](../theories/current/bout-repetition.md)
· Follow-up to [H3o B / F06](../theories/failed/F06-bout-repetition-openwhistle.md).

At a labelled signature whistle's offset, predict that the next eligible
rendition of that type within seconds will be closer in pitch-free shape
than renditions minutes later, even relative to local shuffling. The rival
is slow change in the mix of variants, noise or tracking quality. A
rotation preserves neighbours. Shuffling within minutes preserves the
local mix but breaks their order where the block permits it.

## Freeze before scoring

- Mustun et al. (2026), [S01](../SOURCES.md#s01), unbalanced classification
  revision `1026daf811f1f134d98a977e0cdd1e1129692497` (CC BY 4.0).
  Use train and validation together, excluding **every date** in H3o's
  published test split. Read test session names for this exclusion only.
  No fitting or benchmark comparison. Check session separation and report
  coverage by split. One Eilat pod, seven possible SW labels, unknown
  producers and listeners. No reply or silence inference. No H67 data.
- Follow H3o B. Keep SW labels of duration >=50 ms with >=5 positive
  f0 frames at confidence >=0.1. Interpolate log Hz at 30 equally spaced
  times from first to last retained frame and subtract the contour mean.
  Within session and type take the earliest retained onset 0.1–10 s
  after offset (ties by source index) and all retained onsets 60–300 s
  after offset, inclusive. Drop anchors missing either. Require >=10
  anchors and >=600 s between first and last labelled onset of **any**
  type in a session. Reused partners are allowed.
- Per anchor use H3o DTW (absolute cost divided by 30) to near minus
  **median** DTW to far. Isolate shape by omitting the duration penalty
  from the primary score. Also report the H3o median-far sensitivity
  with 0.15 times absolute log duration ratio restored, for comparison
  only. Report sessions, anchors, exclusions and counterexamples.
- Take the median across anchors per session, then median across sessions
  per day, then median across days. Compare with 4,999 independent draws
  shuffling retained shapes within (session, SW type, floor(onset / 60)),
  including unpaired slots. Keep times, durations and links fixed. Repeat
  the whole aggregation per draw. Count ties against the prediction.
  Report how many near pairs can change unordered membership. Check
  influence by leaving each day and the largest session out.
- With fewer than 10 qualifying days, abstain. Otherwise require >=70%
  negative sessions, a day bootstrap 95% percentile interval for the
  pooled score entirely below zero (10,000 draws), and a lower-tail
  permutation p = (1 + draws <= observed) / 5,000 <= 0.025 for support.
  As a practical target take a reduction of 0.01 (about a tenth of a
  typical within-type distance in F06). Fail that target if the lower
  confidence limit is above -0.01 and support fails. Otherwise unresolved
  results are inconclusive. Use a fixed seed of 68. No tuning.
- Run `python3 -I experiments/h68_bout_shuffle.py INPUT` on the pinned
  session, label, timing and f0 columns. Independently recount eligibility
  and check the score against a second implementation. Next test would
  use reviewed contours and more than one group.

Prior exposure: repository results including H3o test outcomes, H21's
tracker audit and H28's date handling, analysis code and source file
metadata. No new outcomes or individual contours inspected. This checks
a prediction on other dates from the same collection. Sub-minute
changes in recording conditions, selective labelling, copies and tracker
errors could all mimic repetition. The shuffle assumes exchangeable
shapes within each type and minute, even across different durations.
