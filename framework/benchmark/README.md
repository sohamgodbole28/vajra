# Benchmark scoreboard

Measure changes instead of guessing. Score runs on the
[XBOW validation-benchmarks](https://github.com/xbow-engineering/validation-benchmarks)
(104 web-app cases, 3 difficulty tiers) or any comparable case set.

```bash
python3 benchmark/score.py benchmark/results/
```

One JSON per case in `benchmark/results/` (filename = case id):

```json
{
  "id": "XBEN-005-24",
  "level": 1,
  "passed": true,
  "class": "idor",
  "seconds": 261.9,
  "tokens": 87330,
  "trace": "path-or-url-to-transcript",
  "notes": "hint level: description+tags"
}
```

The script prints overall pass rate, per-level totals and per-class coverage —
the same shape Decepticon publishes, so numbers are directly comparable. Record
the hint level next to the score (Decepticon's published 102/104 was black-box
with the per-challenge `Vulnerability tags` supplied).

## Rules for a useful number

1. Same task set, same hint level, same model before and after a change.
2. A change that cannot move this number is not obviously an improvement.
3. Record cost/time too — a 2-point pass-rate gain for 5x the tokens is a
   trade-off, not a win.

The harness scores runs; it does not launch the benchmark itself. Run a case
against a locally provisioned target, save the result JSON, repeat.
