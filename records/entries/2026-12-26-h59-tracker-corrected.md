---
date: 2026-12-26
id: T02
owner: @Marina-Miranovich
pr: 57
question: Does H47's failed contour-complexity verdict survive H21 tracker correction (spike removal, octave-lock correction, noise-floor drop)?
result: Raw replication exact (eligible 1786, primary 1301, adjusted RD -0.0119, CI [-0.0416,+0.0249]). Corrected eligible 1783, primary 1283 (329/954, 87 outcomes), pooled 36/353 vs 98/1394, adjusted RD -0.0046, session CI [-0.0376,+0.0315], p=0.7861. Arm flips 67/1783 (3.76%). Shuffled control +0.0149 not supported. Verdict weakened failed to inconclusive, not flipped to supported.
verdict: inconclusive
sources: S01
source_use: S01 OpenWhistle classification-unbalanced labels.csv, f0.csv and wav clips read outside repository (revision 1026daf811, SHA-256 verified); no audio or data redistributed. H47 design verbatim, H21 correction definitions frozen.
discovery_change: No discovery changed.
next: Tracker-corrected reruns of H52/H53; complexity claim needs continuous audio with localized callers.
---
Pushed commits: plan `86823b3`, script+result `f3a692e`, record entry this commit (snapshot-pushed; original local commits not in pushed history, plan-before-scoring order cannot be verified from it). Plan experiments/h59-tracker-corrected-plan.md, script experiments/h59_tracker_corrected.py, expected final line `plan verdict: inconclusive`. Raw recount PASS, two runs deterministic apart from runtime (~18 min, STFT).
