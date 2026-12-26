---
date: 2026-12-26
id: T02
owner: @Marina-Miranovich
pr: 53
question: Does a slowing same-type bout (last interval / median earlier bout intervals > train upper tercile) end within 120 s (<=2 further same-type onsets) more often than a speeding-up bout?
result: Held-out eligible 831 (265/245/321, 282 outcomes, 71 sessions); primary strata 535 (244/291, 169 outcomes, 51 sessions). Pooled 112/265=42.26% vs 104/321=32.40%; adjusted RD +0.0972, session CI [+0.0098,+0.1842], p=0.0116. Dose non-monotone (+0.0364/+0.0071/+0.1169), placebo-type RD +0.3356 on 15 primary opps, any-type ending RD +0.0855 near primary; elapsed-length baseline RD +0.1047, reversed -0.0972.
verdict: inconclusive
sources: S01
source_use: S01 OpenWhistle classification-unbalanced labels.csv only (revision 1026daf811, SHA-256 verified in script), read outside the repository; no audio or data redistributed. Train split froze tercile cuts and baseline; validation+test scored once.
discovery_change: No discovery changed.
next: Frozen ratio/cuts on exhaustively detected continuous audio, or preregistered extreme-slowdown threshold with better-powered placebo and any-type contrast as primary rival.
---
Plan: experiments/h55-bout-slowdown-plan.md. Pushed commits: plan `e0065e4`, script+result `061a894`, record entry this commit (snapshot-pushed; original local commits not in pushed history, plan-before-scoring order cannot be verified from it). Script: experiments/h55_bout_slowdown.py,
expected final line `plan verdict: inconclusive`. Recount PASS, two
runs deterministic apart from runtime. Estimate strongly positive
but dose non-monotone and placebo/any-type controls veto support
under the frozen rules.
