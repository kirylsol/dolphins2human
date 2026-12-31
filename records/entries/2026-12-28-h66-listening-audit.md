---
date: 2026-12-28
id: T02
owner: @kirylsol
pr: 75
question: Can blind listening to H66 alerts guide human review, and how much independent S01 audio remains for validation?
result: Astra and the Neon majority matched on 20/20 screen decisions but shared two misses. They heard whistles in 57 vs 42 of 100 alerts, with 71 matching decisions and 11 Astra abstentions. The published H67 manifest retains 5,978.4 of 7,255.6 seconds after restricting to 2021+ and excluding H66 development rows, before session checks.
verdict: proposal
sources: S01
source_use: Mustun et al. OpenWhistle detection validation c2e89807b511 for 20 clips, Pretraining 54c553f649 shard 00000 for 100 H66 alerts, Wav2Vec2 737962cf0060 with the primary top4 head. Compared listening votes and checked row reuse against @Marina-Miranovich's H67 toolkit v1 manifest. Includes a derived index of the 100 alerts (row, year, sample bounds). No audio or source files redistributed.
discovery_change: No discovery changed.
next: Fix the H67 annotation display and coverage record, adjudicate disagreements blind, separate merged events on development audio, commit a sampling and scoring specification, replenish the independent sample and require every H60 criterion before labeling.
---
Plan 4335b76 followed the exploratory listening results and preceded the manifest comparison. No continuous human reference was scored. After an independent GPT-6.3 Astra review on 2026-12-31, the alert index was added so the durations, year counts and leave-one-segment-out range can be recomputed, and the plan gained dated clarifications. No reported number changed. Astra was also one of the listeners.
