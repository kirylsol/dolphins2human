---
id: NEW-bout-repetition
title: Bout repetition, does a wild whistle resemble the next whistle more than one a few minutes later?
needs: A within-minute comparison on continuous recordings from additional groups, with reviewed contours and independently identified callers. H68 found that nearby whistles were more alike on other OpenWhistle dates but could not separate that effect from local changes in the mix of contours.
---
# Bout repetition

**Stage:** [PATTERN](../../README.md#what-can-one-dolphin-tell-another). **Status:** open. Inconclusive on DCLDE 2011 (files too short). On OpenWhistle (2026-12-22) part A is supported (a whistle is closer to the next labelled whistle than to whistles minutes later) and part B is refuted (within one signature type, nearby renditions are not closer than renditions minutes apart), so the part A effect fits identity, the plan's named rival, better than within-signature bouts. [H68](#h68-a-shuffle-within-each-minute) found a small within-type difference on other days. It did not clear the local shuffle control.

Bottlenose signature whistles are often produced in bouts of near-identical repeats, a pattern described mainly from recordings of known animals such as Sarasota's ([S04](../../SOURCES.md#s04)). If wild groups recorded on one hydrophone do the same, a whistle should resemble the whistle that follows it within seconds more than whistles from the same recording minutes away. This track is related to [T03 · Copies](copies.md) (similarity between whistle types) and [T01 · Whose whistle?](whose-whistle.md) (a bout of repeats would be one animal's signature).

## The question

In wild bottlenose recordings ([S02](../../SOURCES.md#s02)), is a whistle closer in pitch-free contour shape to the next whistle (starting 0.1 to 10 s after it ends) than to a whistle 60 to 300 s later in the same file, beyond what a circular shift of the shape sequence against the timeline gives?

## Plan

The plan was committed before any scoring: [h3-bout-repetition-plan.md](../../experiments/h3-bout-repetition-plan.md). The script is [h3_bout_repetition.py](../../experiments/h3_bout_repetition.py). Shape distance is DTW on 30-point, mean-subtracted log frequency, plus 0.15 times the absolute log duration ratio. The weight 0.15 was fixed on development bottlenose files as the ratio of the median shape distance to the median log duration ratio over all within-file pairs, a scale match that does not look at near or far pairs.

**Rival explanation.** Slow drift: who is near the hydrophone, their distance, the noise and the group's mix change over minutes, so nearby whistles are similar without any animal repeating itself.

## Result 2026-12-21

**Verdict: inconclusive.** The planned test abstained on every evaluation file. No bottlenose or common dolphin evaluation file reaches the plan's 10 minutes of span (they run 1.7 to 2.7 minutes), so the planned criteria could not be scored. Only one development file (15.2 minutes) qualifies. Relaxed sensitivity analyses, labelled as deviations, lean against the hypothesis but cannot decide it.

### Planned analysis (50 or more whistles and 10 minutes or more)

| Group | Files qualifying | Result |
| --- | ---: | --- |
| Bottlenose evaluation | 0 of 6 | abstain |
| Common evaluation | 0 of 6 | abstain |
| Common development | 0 of 12 | abstain |
| Bottlenose development | 1 of 7 | Qx-Tt-SCI0608-N1-060814-123433: 1,417 whistles, 1,403 with both partners; median near 0.185 vs far 0.186; file median of near minus far -0.003; shift-null percentile 1.00 (the shifted sequences gave near pairs even closer than observed); 122 candidate repeats (8.7% of near pairs, 5% expected if near and far were alike) |

### Deviation A: span rule dropped, everything else as planned

Files with at least 50 whistles of 50 ms or more. Far pairs then exist only for whistles in the first minute of a 2-minute file, and no 2-minute file allows a shift of 60 s for every shape, so the shift null cannot be computed on evaluation.

| Group | Files near closer | Median of file medians (near minus far) | Bootstrap 95% over files | Shift-null percentile | Whistles with both partners | Candidate repeats |
| --- | ---: | ---: | --- | ---: | ---: | ---: |
| Bottlenose evaluation | 4 of 6 (67%, plan needs 70%) | -0.012 | -0.040 to 0.012 | not computable | 1,242 | 85 (6.8%) |
| Common evaluation | 4 of 6 | -0.021 | -0.031 to 0.020 | not computable | 1,072 | 71 (6.6%) |
| Bottlenose development | 7 of 7 | -0.011 | -0.140 to -0.006 | 0.981 (2 files) | 2,159 | 183 (8.5%) |
| Common development | 9 of 12 | -0.011 | -0.017 to 0.002 | 0.419 (6 files) | 6,424 | 393 (6.1%) |

Per file, bottlenose evaluation (deviation A):

| File | Whistles | Span (min) | With both partners | Near median | Far median | Near minus far | Candidate repeats |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| FS480Palmyra070924x03x0002 | 694 | 2.0 | 238 | 0.194 | 0.237 | -0.021 | 14 |
| palmyra072006-060808-001522 | 586 | 2.7 | 280 | 0.188 | 0.235 | -0.042 | 24 |
| palmyra072006-060808-234000 | 387 | 2.0 | 202 | 0.233 | 0.251 | -0.038 | 17 |
| B14h20m06s08jan2011y | 135 | 2.2 | 78 | 0.180 | 0.169 | 0.023 | 6 |
| CC0704-TA15-070406-140350 | 895 | 2.0 | 353 | 0.189 | 0.181 | -0.003 | 16 |
| CC0808-TA12-080820-154920 | 400 | 2.0 | 91 | 0.236 | 0.235 | 0.001 | 8 |

### Deviation B: span rule dropped, far = 30 to 120 s, shifts of at least 30 s

| Group | Files near closer | Median of file medians | Bootstrap 95% | Shift-null percentile |
| --- | ---: | ---: | --- | ---: |
| Bottlenose evaluation | 4 of 6 | -0.009 | -0.017 to 0.019 | 0.080 (4 files) |
| Common evaluation | 4 of 6 | -0.019 | -0.035 to 0.025 | 0.995 (2 files) |
| Bottlenose development | 6 of 7 | -0.010 | -0.039 to -0.003 | 0.718 (5 files) |

Neither deviation meets any of the plan's three criteria on evaluation. Under the plan's refutation rule the deviation A interval includes zero, but the verdict does not rest on a deviation.

### Other numbers

- **Absolute pitch** (no mean subtraction) separates near from far more clearly than shape does: bottlenose evaluation near 0.501 vs far 0.637 (deviation A, median of file medians), common evaluation 0.551 vs 0.614. Similar pitch nearby is what slow drift or one animal staying close would also give.
- **Lag profile** (exploratory, median distance to every later whistle by gap): bottlenose development 0.205 at 0.1 to 10 s, rising to 0.224 at 120 to 300 s; bottlenose evaluation flat, 0.221 at 0.1 to 10 s and 0.219 at 120 to 300 s. A gradual rise is the drift pattern. There is no sharp drop at short gaps.
- **Failed first version, kept for the record.** The first run took the far distance as the mean over every candidate 60 to 300 s later. Distances are right-skewed, so one near draw minus a mean is biased towards "near closer": that version gave 6 of 6 bottlenose evaluation files near closer (median -0.026). The plan names "a whistle", so the script now draws one far whistle per whistle with a fixed seed. Far as the median over every candidate gives 5 of 6 (median -0.014).

### Counterexamples

- **B14h20m06s08jan2011y** (bottlenose, Southern California, 2011): the next whistle is farther than a whistle a minute later, near 0.180 vs far 0.169 (deviation A), and again in deviation B (+0.022).
- **CC0808-TA12-080820-154920** (bottlenose, Southern California): near 0.236 vs far 0.235 (deviation A), +0.016 in deviation B.
- For common dolphins, CC0808-TA26-080826-163000 has near 0.188 vs far 0.166.

### Limits

- **Files too short.** Every evaluation file covers about 2 minutes, so far pairs come from the first minute only and the 60-second shift null cannot be drawn. That is why the verdict is inconclusive and not failed.
- **The planned null does not test drift, or even chance.** A circular shift moves the whole shape sequence against the clock, so neighbouring shapes stay neighbours. It asks whether clock gaps matter beyond order. On the one long file the shifted sequences gave near pairs closer than observed (percentile 1.00), probably because the observed near pairs exclude whistles that overlap or follow within 0.1 s, while shifted ones include them.
- **Drift is not ruled out.** Near closer than far is what both bouts and drift predict. A between-group difference here could also reflect equipment, which differs by site and species in DCLDE.
- **One hydrophone, many animals.** Nothing here says which dolphin made a whistle, so a repeat of a shape is not shown to come from one animal.
- **Annotation choices.** Analysts may split one whistle into parts more than 0.1 s apart, which would count as near-identical near pairs.
- **Small effects.** File-level differences are about 0.01 against distances near 0.2, with one random far whistle per whistle.

### Next test

Find bottlenose recordings annotated without gaps for at least 10 minutes, ideally from several groups. Run the frozen script, and add a control that shuffles shapes within 60-second blocks. That keeps drift and breaks the order inside a bout. Bouts predict that near pairs beat the block shuffle. Drift predicts that they do not.

## Replication on OpenWhistle 2026-12-22

**Verdicts: (A) all whistles, supported. (B) same signature type, refuted.** Plan committed before scoring: [h3o-bout-repetition-openwhistle-plan.md](../../experiments/h3o-bout-repetition-openwhistle-plan.md). Script: [h3o_bout_repetition_openwhistle.py](../../experiments/h3o_bout_repetition_openwhistle.py), which imports round one's `dtw_batch` and `allowed_shifts` unchanged and keeps round one's duration weight 0.15.

Data: OpenWhistle unbalanced classification ([S01](../../SOURCES.md#s01)), revision 1026daf811, published test split only: 1,253 labelled whistles in 62 sessions (Nov 2019 to Mar 2020, one captive pod). 37 whistles abstain (fewer than 5 f0 frames at confidence 0.1; none is under 50 ms). 41 sessions span at least 10 minutes.

### Planned analysis

| | (A) all whistles | (B) same signature type |
| --- | --- | --- |
| Whistles used | 1,216 | 1,106 (signature types only) |
| Whistles with both near and far, any session | 514 | 294 |
| Qualifying sessions (>= 10 such whistles, >= 10 min span) | 18 | 7 |
| Sessions with near closer (plan needs 70%) | 17 of 18 (94%) | 5 of 7 (71%) |
| Median of session medians, near minus mean far | -0.046 | -0.025 |
| Session bootstrap 95% | -0.070 to -0.034 | -0.030 to +0.003 (includes zero) |
| Shift null: observed vs null median (2.5th percentile) | -0.046 vs -0.022 (-0.037), 18 of 18 sessions | -0.013 vs -0.014 (-0.033), 4 of 7 sessions |
| Share of null at or below observed | 0.001 | 0.54 |
| Candidate repeats (near below the session's 5th percentile of far) | 53 of 453 near pairs (11.7%, 5% if near = far) | 13 of 218 (6.0%) |

Distances are DTW on 30-point, mean-subtracted log frequency plus 0.15 times the absolute log duration ratio; a typical within-session distance is about 0.15 to 0.25.

### Sensitivity (labelled, not in the verdict)

Round one found that a mean over right-skewed far distances favours "near closer". The plan names the mean, so it stays primary, but both other far rules are printed:

| Far rule | (A) near closer | (A) median (bootstrap 95%) | (B) near closer | (B) median (bootstrap 95%) |
| --- | ---: | --- | ---: | --- |
| Mean over candidates (planned) | 17 of 18 | -0.046 (-0.070 to -0.034) | 5 of 7 | -0.025 (-0.030 to +0.003) |
| Median over candidates | 16 of 18 | -0.024 (-0.059 to -0.017) | 4 of 7 | -0.004 (-0.016 to +0.005) |
| One random candidate | 16 of 18 | -0.036 (-0.075 to -0.032) | 4 of 7 | -0.004 (-0.038 to +0.006) |

Part A holds under every far rule; part B moves towards zero once the mean's bias is removed. The shift null uses the same mean statistic, so the null shares that bias; its median for A (-0.022) is itself below zero.

**Exploratory, added after the first run:** in part A the near partner has the same label as the whistle for 340 of 453 near pairs (75%), against 42% of far candidates on average. Most of A's effect could therefore be the same dolphin (or signature type) whistling again within seconds, which is the identity rival the plan named.

### Counterexamples

- **Exp_02_Mar_2020_1145am** (A): near 0.238 vs far 0.177, session median +0.023, the one qualifying session where the next whistle is farther.
- **Exp_06_Jan_2020_0945am**: A barely negative (-0.016, near 0.211 vs far 0.210); in B the same session goes the other way, +0.025 (near 0.200 vs far 0.181).
- **Exp_17_Nov_2019_1545pm** (B): +0.002, near 0.107 vs far 0.125 by medians, but the session median of differences is above zero.

### Open choices and limits

The script prints 14 choices fixed before scoring. The ones that matter most: abstaining whistles are dropped before pairing; part B uses only `SW_` types and keeps sessions as the unit; the 10-minute span counts every labelled onset; the shift null is round one's rotation of shapes against fixed time slots, with sessions (B: types) that allow no 60 s rotation left out (3 of 7 in B); counterexamples are the sessions with the largest positive medians. Seed streams for the null, bootstrap and extras are separate; the first run, which shared one stream, gave the same verdicts (B null percentile 0.56).

- **B is small.** Seven sessions qualify and the interval's upper end is +0.003, so "refuted" is the plan's rule applied to a thin sample, not a strong negative.
- **Labels are not exhaustive and come in clusters.** "Next labelled whistle" is not "next whistle"; unlabelled whistles between two labels are invisible here.
- **A signature type is not a verified caller.** In a pod of seven, two renditions of `SW_Luna` most likely come from Luna, but copies by others are possible ([T03](copies.md)).
- **The shift null keeps neighbours together** (round one's limit), so it tests clock gaps beyond order, not chance. The block-shuffle drift control was left for [H68](#h68-a-shuffle-within-each-minute).
- **One captive pod and one hydrophone setup.** This is a reanalysis of OpenWhistle, not a biological replication in the wild.

### Next test

Within each signature type, compare near pairs against a shuffle of renditions inside 60-second blocks of the same session, and weight far partners by a median rather than a mean. If within-type near pairs still do not beat that control on sessions outside the test split, the "bout" pattern on one hydrophone is mostly who is whistling, not how a dolphin repeats itself.

## H68 A shuffle within each minute

**Inconclusive, 2027-01-02.** In 25 of 32 sessions the next labelled
whistle of the same signature type was closer in shape than typical
renditions minutes later. But we often got as much resemblance after
scrambling the order within each minute. These data do not establish
that one rendition predicts the next beyond the local mix.

[Plan](../../experiments/h68-bout-shuffle-plan.md) (7e27661) ·
[Run the analysis](../../experiments/README.md#h68-within-minute-control-for-h3o-b) ·
[Earlier result F06](../failed/F06-bout-repetition-openwhistle.md)

**What changed from H3o B.** The old rotation kept neighbouring
contours together. Here we shuffle contours without replacement
within each session, signature type and 60 s block. Blocks start at
recording time zero. We keep the times and all partner links fixed.
Even eligible contours without partners can move. For 852 of 883 near
pairs the shuffle could change at least one member of the unordered pair.
It preserves local variation in which contours are present, including
changes due to tracking or recording conditions.

At offset, predict closer resemblance to the first retained same-type
onset 0.1–10 s later than to the median of all same-type renditions
starting 60–300 s later. We score this conditional prediction only
when both are available. Distance is dynamic time warping (DTW) on
30 log-frequency points after subtracting each contour's mean. We
take the median of near minus median far per session, then per day,
then across days. Negative values favour near.

| Planned comparison | Observed | Criterion |
| --- | ---: | --- |
| Negative sessions | 25/32 (78%) | ≥70% |
| Median shape difference | −0.00797 | 10,000 day resamples gave a 95% interval wholly below zero [−0.01874, −0.00232] |
| Within-minute shuffle | median −0.00657 | 1,608/4,999 draws as low or lower, p = 0.3218 with the plus-one correction, above 0.025 |

The interval measures the raw near–far contrast. The shuffle asks
whether the observed order adds information. That last check failed,
and the interval still includes the planned −0.01 target. Restoring
H3o's duration penalty gives −0.01240 as a sensitivity check only.

### Which days contributed?

Mustun et al. (2026), [S01](../../SOURCES.md#s01), Eilat, November 2019
to March 2020. No session crossed splits. We used only session names
from H3o's test split (1,253 rows, 62 sessions) to remove **all 44 test
dates**. This excluded another 3,691 rows in 101 sessions. Nothing
was fitted. These are other dates from the same collection.

| Split | All rows / sessions / days | Outside test dates | Scored anchors / sessions / days |
| --- | ---: | ---: | ---: |
| Train | 5,848 / 145 / 59 | 2,713 / 68 / 25 | 710 / 25 / 14 |
| Validation | 1,253 / 54 / 40 | 697 / 30 / 20 | 173 / 7 / 7 |
| Combined, counting each day once | 7,101 / 199 / 68 | 3,410 / 98 / 28 | 883 / 32 / 18 |

- Excluded 263 non-signature labels and 38 with fewer than five usable
  frames. Of 3,109 retained whistles, 1,448 lacked a near partner and
  another 655 lacked a far partner. Of the 1,006 left, 123 came from
  excluded sessions. Of 66 excluded sessions, 51 had too few
  anchors (<10), one had too short a span (<600 s) and 14 failed both checks.
- Near was closer for 504/883 anchors and 14/18 days. Partners can
  recur. The session with most anchors, `Exp_08_Jan_2020_1245pm`,
  went the other way (+0.01504, 66 anchors), as did
  `Exp_16_Jan_2020_1245pm` (+0.03172, 34). Omitting the largest
  session gave −0.00951. Omitting one day gave −0.00880 to −0.00713.
- A separate implementation read the Parquet columns directly and
  reproduced eligibility, DTW, pooled scores and the day interval.
  Random ranks within blocks (seed 20270102, 4,999 draws) gave
  p = 0.3260. This checks computation on the same recordings.

**Limits.** Luna and Neo labels account for 510 and 300 anchors.
The other labels contributed 47 Nikita, 17 Nana, 7 Yosefa, 2 Dana
and 0 Shy. [H28](../failed/F28-whistle-order.md) explains why type
cannot identify the producer. Labels are selective and [H21](tracker-and-power-audit.md)
found pitch tracking errors. The test assumes shapes can be exchanged
within each type and minute, even across different durations. It can
miss repetition that fills a whole block, and faster changes in noise
can mimic repetition. We did not audit audio or compare recorders.
A decisive follow-up needs continuous coverage, reviewed contours and
known callers in additional groups.
