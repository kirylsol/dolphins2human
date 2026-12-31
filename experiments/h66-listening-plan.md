# T02 · Can listening to detector alerts guide the next annotation round?

**Exploratory, 2026-12-28.** Before this commit we saw the H60–H66 results,
the 20-clip screen, all three Neon reviews and Astra's review of 100 alerts.
This records the next decisions. It cannot preregister those observations.
It complements the [H67 annotation proposal](https://github.com/kirylsol/dolphins2human/pull/74).

## Question and competing explanations

After a complete H66 alert, can a reviewer hear a distinct tonal whistle
anywhere inside it? An alert is a merged run of positive windows. It can
contain zero, one or several whistles. The unit is one interval, regardless
of playback speed. No caller, listener, reply window or behavior is assigned.

Astra may hear faint whistles that Neon misses. It may instead count other
tones as whistles, especially under different playback or recording
conditions. We expect the first explanation to predict more independently
confirmed whistles than confirmed negatives among the eight Astra-positive
intervals rejected by every Neon reviewer. These cases were selected after
seeing the votes. They can guide development only.

## Next decisions

1. Check the frozen H67 manifest against all 86 development rows of
   [OpenWhistle S01](../SOURCES.md#s01) shard 00000. Check shared sessions
   and days where identifiable. Exclude exposed groups from confirmation,
   preserve the original manifest and log replacements before scoring.
2. Blind two trained reviewers to detector and model votes. Shuffle the
   eight cases with agreements and other disagreements from the development
   sample. Use identical audio, full-speed and slowed playback and a
   spectrogram. Mark each contour's onset, offset and uncertainty separately.
   Adjudicate differences and retain unresolved calls. Five or more confirmed
   whistles among the eight favor missed whistles on this set. Five or more
   confirmed negatives favor false alarms. Otherwise leave it unresolved.
   Do not infer population accuracy from this selection.
3. On development recordings compare a rule that separates adjacent tones
   against the unchanged H66 merge. Report one-to-one event matches, misses,
   false alarms, overlap and timing errors. Freeze the rule and threshold
   before independent annotation is opened. If the rule cannot improve
   recall while preserving precision, keep the baseline for comparison.
4. Require every [H60 continuous validation criterion](h60-detector-labeling-plan.md)
   on untouched, fully annotated stretches. Estimate uncertainty by recording
   day where available. Keep ambiguous events and detector abstentions
   visible. If coverage or any required score is missing, stop before
   corpus labeling or reply scoring. Any retuned rule needs a fresh holdout.

## Clarifications, 2026-12-31

Added after an independent review and before any human annotation. The text
above is unchanged. Where they differ, this section applies.

- **H67 status.** The annotation toolkit and its seed-67 manifest were merged
  in #74. The supplemental sample and the H60 test remain open.
- **Five of eight counts alerts.** Each of the eight alerts gets one result
  after adjudication. *Positive* has at least one confirmed whistle.
  *Negative* was reviewed from start to end with no whistle and no
  unresolved candidate. Anything else is *unresolved*. Five or more positive
  alerts favor missed whistles on this set. Five or more negative alerts
  favor false alarms. Several whistles in one alert count once. The result
  cannot show which sound Astra reported, that a whistle was faint, or which
  listener is more accurate.
- **Specification before replacements.** Before drawing any new segment,
  commit a dated sampling and scoring specification that
  1. names the grouping unit. S01 pretraining has no session or day IDs, so
     H60 uses shard and year;
  2. excludes every complete group used to tune the splitter, threshold or
     merge rule, beyond the 86 development rows;
  3. uses H60's detector-density deciles or records H67's acoustic proxy as
     a deviation with its reason;
  4. defines how confirmed quiet and overlap-dense minutes are counted;
  5. computes overlap recall over all reference events in overlap-dense
     stretches, as H60 states;
  6. fixes one matching rule for both the development comparison and the
     test. The H66 transfer check maximized matches with any shared time.
     H67 matches greedily within 250 ms. They can favor different detectors.
