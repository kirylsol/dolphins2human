# When a detector flags ten seconds, how many whistles did it find?

**Exploratory development audit · T02 · 2026-12-28**

[Plan](h66-listening-plan.md) · [Recount](h66_listening_audit.py) ·
[Alert index](h66-listening-alerts.csv) ·
[H60 validation criteria](h60-detector-labeling-plan.md) ·
[H67 annotation work](https://github.com/kirylsol/dolphins2human/pull/74)

A reply test needs the order and timing of individual whistles. A long
alert can cover both the first whistle and the response. A missing label
can mean nobody annotated that part of the recording. Both problems can
change the apparent reply rate.

The [H66 detector](h66-finetune-background-plan.md) found 223 of 230
curated whistles and flagged 2 of 343 noise clips from sessions outside
supervised training. Its [external test](h66-transfer-results.md) found
that long alerts often covered many events in a different species and
recording environment. We asked a narrower question on the original
[OpenWhistle recordings, S01](../SOURCES.md#s01). Could a blind listener
hear even one whistle inside each alert?

## What the listeners heard

We first tested direct audio delivery and recognition on 20 half-second
clips from 20 validation sessions, ten whistles and ten noise examples.
Three separate Gemini 4 Neon reviewers scored 18, 17 and 18 out of 20.
GPT-6.3 Astra scored 18. Each rejected all ten noise clips. All missed
the same two labeled whistles. The Neon majority and Astra agreed on
every clip, including those mistakes.

The screen required 18 correct, with uncertain answers counted against
the score. **Neon B fell short.** The exploratory three-reviewer audit
retained B. We preserve those votes and show what changes without B below.
Astra passed before continuing. Claude Sonnet 5.5 could not receive audio
through the tested interface and contributed no votes.

We then compared the fixed Neon majority with Astra on the same 100
H66 alerts from 75 recording segments, totaling 728 seconds. Each reviewer
heard a different order. None saw detector scores, source filenames, labels,
or other decisions. A vote describes the full alert.

| Neon majority | Astra heard a whistle | Astra heard none | Astra unsure | Total |
| --- | ---: | ---: | ---: | ---: |
| Heard a whistle | 40 | 1 | 1 | 42 |
| Heard none | 17 | 31 | 10 | 58 |
| Total | 57 | 32 | 11 | 100 |

- Presence decisions matched on 71 of 100 alerts. Among the 89 definite
  pairs, 71 agreed. Removing one recording segment at a time gave 70.4%
  to 72.6% agreement across all decisions. This measures sensitivity to
  one segment. It does not establish independence by day or session.
- Neon reported several whistles in 30 alerts, one in 10 and an unclear
  count in two. Astra reported several in 41, one in 13 and an unclear
  count in three. Multiple whistles can occur one after another.
  These counts cannot establish overlap.
- All three Neon reviewers heard whistles in 28 alerts. Astra heard
  whistles in all 28. In **eight** other alerts all three reported none
  and Astra reported whistles. They came from seven segments in 2023,
  which supplied 53 of the 100 alerts. This pattern emerged after scoring.
  Differences in recording conditions, playback and sensitivity to
  other tones could explain it. Only on proposal 78 did Astra report
  no whistle where the Neon majority heard one.

**Sensitivity to reviewer B.** Requiring agreement between A and C
gives 35 positives, 47 negatives and 18 unresolved. Of the 72 alerts
where A and C agree and Astra gives a definite answer, 62 match
(34 positive and 28 negative). The other ten split nine to one toward
Astra hearing a whistle. This comparison leaves out harder cases.

These are listening judgments on selected alerts. There is no human
reference for them. We cannot rank the listeners, estimate event precision
or count missed whistles outside alerts. No whistle type, caller, listener
or reply has been identified.

## Protect the independent test

The published [H67 sample](h67-gold-gate-prep-plan.md), merged in
[#74](https://github.com/kirylsol/dolphins2human/pull/74), uses some of
the same recordings. We joined its seed-67 manifest to
H66 by shard and zero-based row. Of its 639 segments, **72** are
among H66's first 86 development rows. Of these, 63 contain one or more
audited intervals. Exclude the entire development slice from confirmation.
This checks row reuse only. It cannot rule out shared sessions, days or
other copies. Recording lengths below count whole segments once.

| Selection from the original manifest | Segments | Seconds |
| --- | ---: | ---: |
| All published segments | 639 | 7,255.6 |
| H67 primary years, 2021 onward | 570 | 6,655.6 |
| Primary years excluding H66 development rows | 507 | 5,978.4 |
| Stricter alternative excluding the entire first shard | 435 | 4,997.2 |

Even the row exclusion leaves a shortfall of **1,221.6 seconds** against
two hours. The 13 reserve segments passing the same filters add only
220.4 seconds. At least 1,001.2 more seconds are needed even if all 13
qualify. These durations are upper bounds on independent coverage. The
manifest's quiet and overlap categories are acoustic proxies that need
human confirmation. H67 uses an oversampled detector variant for its
proposals. The overlap check concerns audio, irrespective of model.

**The published sample does not yet qualify as H60's independent test.**
From 2021 onward it is shorter than two hours even before the row
exclusion. Annotating and scoring it as it stands cannot pass H60. Here,
independent means unused in supervised training, tuning or development.
The backbone was
[pretrained on the same Pretraining train shards](https://huggingface.co/dolphinteam/OpenWhistle-Wav2Vec2.0/blob/737962cf00605ddfa4618df9dcde8e4f1f5586e2/README.md#training-and-evaluation-data),
so it may already have heard the sampled segments.

## Proposed order of work

1. **Diagnose the eight disagreements.** Mix the eight with the other
   92 alerts and hide votes and selection reasons. Two trained reviewers
   independently mark contours and uncertainty from the same audio and
   spectrograms. Adjudicate only after both finish. Give each of the
   eight alerts one result, then apply the
   [five-of-eight decision](h66-listening-plan.md#clarifications-2026-12-31)
   to alerts, however many whistles one contains. Treat the result as a
   development diagnostic. Keep these reviewers blind to the separate test set.
2. **Separate events on development audio.** Mark complete stretches,
   including gaps outside alerts. Compare splitting long runs at contour
   boundaries against the original H66 merge on identical stretches.
   Match at most one prediction per reference and vice versa, under one
   rule written down before the comparison. Count missed,
   split and merged events and false alerts per quiet hour. Freeze detector
   weights, threshold, event boundaries, matching and abstention rules
   before opening independent results.
3. **Freeze a supplemental manifest with the H67 contributors.** Keep the
   original list and reasons for every exclusion. Use untouched groups,
   dropping whole shards or years used for threshold tuning. Check session
   and day overlap where possible. Resolve the difference between H60's
   density strata and H67's acoustic proxy in a dated
   [sampling and scoring specification](h66-listening-plan.md#clarifications-2026-12-31)
   before drawing replacements.
   Preselect reserves and their order. Require at least two hours of
   eligible audio, including 30 minutes each of confirmed overlap-dense
   and quiet stretches. Two independent, blinded annotators must mark
   every whistle, including simultaneous ones, with onset, offset, type
   or unknown, and uncertainty. Adjudicate disagreements without proposals.
   **Check the annotation tool first.** The H67 version merged in #74
   cuts 376 of its 639 spectrograms short and stretches them to the full
   segment, so marks can land seconds away. Its export cannot tell a
   reviewed stretch without whistles from one nobody reviewed. Require a
   display checked against sounds at known times, a completion record for
   every segment, and a scorer that refuses missing coverage or SNR.
4. **Run H60 once.** Require event precision and recall each at least
   90%, overlap recall at least 80%, matched signature type accuracy at
   least 85% and mean absolute onset error at most 50 ms. Report misses,
   abstentions, year, hydrophone, signal-to-noise strata and uncertainty
   across days where identifiable. Apply H60's restriction or detection
   model if low-signal recall falls below 70%. Missing evidence or a missed
   target stops corpus labeling. Retesting a revision needs a new holdout.
5. **Only after validation**, label provisionally and audit random labels
   by type and confidence as H60 specifies. Preserve unknown intervals.
   Before a reply test, document eligible caller evidence, freeze the
   outcome window, and compare against each listener's recent activity
   and within-session time shifts on separate sessions.

No discovery or progress check changes. The [earlier warning about
caller identity](../theories/failed/F28-whistle-order.md) still applies.

## Reproduce the counts

Run from the repository root. Python's standard library suffices. The
first command recounts the four original sets of decisions. It joins them
to the [alert index](h66-listening-alerts.csv), which gives each alert's
rank, zero-based row in Pretraining shard 00000, year and sample bounds.
The script checks that hashing those bounds puts the 100 rows in the order
below. That does not cover the years or the 22 alerts left out. It then
recomputes the 728 seconds, 75 segments, year counts and the range
with one segment left out. The index was added on 2026-12-31 after review,
from the table saved with the original audit. The optional
second check uses only the published manifest from @Marina-Miranovich's
[H67 toolkit v1](https://github.com/Marina-Miranovich/dolphins2human/releases/tag/labeling-toolkit-v1).
It verifies the file checksum before reading it and compares the years of
shared segments with the alert index. No toolkit code runs.

```sh
python3 -I experiments/h66_listening_audit.py
work=$(mktemp -d)
url=https://github.com/Marina-Miranovich/dolphins2human/releases/download/labeling-toolkit-v1
curl -fLsS "$url/labeling-toolkit-small.zip" -o "$work/toolkit.zip"
unzip -p "$work/toolkit.zip" manifest.json > "$work/manifest.json"
python3 -I experiments/h66_listening_audit.py --manifest "$work/manifest.json"
```

Expect the counts underlying the two tables above and dispute ranks **5, 19, 29, 40, 69, 89,
95, 97**. By year the alerts number 10 in 2019, 3 in 2020, 34 in 2021 and
53 in 2023. We checked the 400 aligned decisions against the original trial
orders and independently recounted the presence pairs. A separate tally
of the manifest matched the row counts and durations. No audio or models
are included. The index is derived from S01 under its CC BY 4.0 terms.
The 80 individual answers to the 20-clip screen are not included, so those
scores can be checked only against the misses listed below.

### How the samples were built

- **Source.** Faadil Mustun and colleagues, [OpenWhistle, 2026,
  CC BY 4.0](../SOURCES.md#s01). Use the ledger's pinned Detection-Finetuning
  and Pretraining revisions. The previously proposed calibration set was
  unavailable at the time. This was a new exploratory screen.
- **Screen.** Join the 840 validation clips to the split manifest by
  filename. Sort by the hexadecimal SHA-256 of UTF-8
  `listening-v1/{filename}`. Alternate noise and whistle, starting with
  noise, taking the first eligible clip from an unused session each time.
  All four missed selections 10 and 18 in that order. B also missed 6.
  They received separate shuffled orders without class hints. These clips
  are from an existing validation split, with no claim of independence
  from all prior model development.
- **Audit.** Use the [H66 primary run](README.md#independent-h66-transfer-check)
  at `2ce4eed`, backbone revision `737962cf00605ddfa4618df9dcde8e4f1f5586e2`,
  seed-zero `top4` weights with SHA-256
  `cb5a6e56941c91e2b1d169f26b673559e2039cfd38564de8a86667619bfa0f6d`.
  In the first 86 rows of Pretraining shard 00000 (909.2 seconds), H66
  flagged 2,885 of 3,345 one-second windows at 0.50, stepping by 0.25 s.
  Merging touching or overlapping positives within each segment gave 122
  alerts. Rank by ascending hexadecimal SHA-256 of UTF-8
  `H66-audit-v1/{row}/{start}/{end}`, with zero-based row and integer
  sample bounds at 44.1 kHz. Take ranks 1–100 without filtering. If the
  run or weights differ, treat it as a new sample.
- **Listening.** Each trial played the full source excerpt at normal,
  half and quarter speed with corresponding pitch shifts. Each listener
  reported the spoken controls at both ends of every ten-trial reel.
  Reviewers used audio alone. Astra received mostly 24 kHz mono MP3
  with additional WAV playback during setup. Neon used its own audio
  interface. The controls verify delivery. Faint tones may still go unheard.
  Score one vote per original. Two Neon presence votes suffice, with
  two matching counts required for single or multiple. Keep unsure
  separate. The recount reproduces the arithmetic. A new listening
  pass may give different judgments.
