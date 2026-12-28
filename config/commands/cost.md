---
description: Show cost tracking and ROI for this engagement.
agent: vajra
---
Show engagement cost data.

Run these in sequence:
1. `python3 __VAJRA_HOME__/tools/cost.py summary`
2. `python3 __VAJRA_HOME__/tools/cost.py roi`
3. Budget gate: `python3 __VAJRA_HOME__/tools/cost.py budget` (set with `--usd <cap>`; exits 1 when exceeded).
4. Provide analysis: which agents consumed the most, whether the spend is justified by findings.

## Top-Tier ROI Review

Cost review is a hunting control, not accounting trivia.

- Segment spend by phase: recon, ranking, hunting, validation, reporting, rework.
- Flag any agent class with high spend and low durable output: no new surface, no killed hypotheses, no confirmed evidence.
- Compare spend to expected value: bounty range, report probability, duplicate risk, and remaining proof work.
- Recommend one concrete budget move: continue, pivot class, reduce parallelism, raise min-score, skip noisy targets, or run a focused chain pass.
- Treat repeated false positives as a training signal. Link the spend spike to `/learn`, `/brain`, or rules updates.
