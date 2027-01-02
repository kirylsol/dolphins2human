---
date: 2027-01-02
id: NEW-bout-repetition
owner: @Anatolt
pr: 77
question: On dates outside H3o's test split, does the next labelled rendition of the same signature type resemble the current one beyond a within-minute shuffle?
result: Near distance was below median far distance in 25/32 sessions (883 anchors, 18 days). Median near minus far DTW −0.00797 (day bootstrap 95% CI −0.01874 to −0.00232) vs −0.00657 after shuffling within session, type and minute. 1,608/4,999 draws were as low or lower (p = 0.3218).
verdict: inconclusive
sources: S01
source_use: Mustun et al. (2026) OpenWhistle classification unbalanced 1026daf811 (CC BY 4.0). We used test session names to exclude 44 dates. Train and validation session, label, times, duration and f0 tracks gave 30-point centred log contours for same-type DTW. No audio, images or data redistributed.
discovery_change: No discovery changed.
next: Test the within-minute contrast on continuous recordings from additional groups with reviewed contours and known callers.
---
Plan 7e27661. OpenAI Codex wrote the plan, code and report. A second Codex implementation independently read the same Parquet columns and reproduced the counts and observed score.
