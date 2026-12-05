# Revision — young-game growth estimate (round 2)

## Why revise
The kit's local check failed `thinking_revised`: `main.py` was written once
in full and never revised. This pass is a genuine revision, not a reword:
it fixes a real hole found by diagnosing every miss and false positive on
the 12 practice snapshots (`diag_miss.py`).

## The hole
The mature branch (games with ≥7 active days) guards growth with
`min(early, late, overall)` log-slopes — a game must grow in both halves.
The young branch (fewer than 7 active days) had no such guard: it took the
growth rate from a single 2-day ratio, `min(log(d[-1]/d[-2]), 0.15)`. On a
flat series that ratio is pure day-to-day noise, so a flat young game with a
lucky last-day uptick got r = 0.15/day and a 100k–490k projection, crowding
out real growers. Diagnosis: 19 of the 31 false positives on the practice
set were young games (nact 2–5, late slopes 1.2–1.7, 30-day outcomes only
9k–71k), while genuine young breakouts were ranked 11th–161st.

A second, smaller flaw in the same branch: the base level was
`sum(d[-3:])/3`, which divides by 3 even when only 1–2 days have visits,
understating a young game's current level by up to 3x.

## The fix (in `project()`, young branch only)
- Growth rate = log-slope over **all** active days (noise averaged out),
  capped at 0.15/day, floored at −0.05.
- Shrinkage: rate × (k−1)/(k+1) for k active days — an estimate resting on
  few observations is pulled toward 0. A 1-day-old game has no growth
  evidence at all: rate 0.
- Base level = mean of the last three **active** days (not last-3 calendar
  days divided by 3).
- Dead code removed: `NEW_R` (only used by the old branch). Module
  docstring updated to describe the new handling.

Untouched on purpose: the week gate (0.89), the mature branch, list-length
rules, cutoffs, quality weights and penalties — the fault was local to the
young branch, and the gate's zero-week behaviour must not change.

## Verification (official checker, all 13 public examples)

| example | before | after |
|---|---|---|
| ex1 | 1.000 | 1.000 |
| p01 | 0.168 | 0.195 |
| p02 | 0.130 | 0.381 |
| p03 | 0.414 | 0.586 |
| p04 | 0.367 | 0.500 |
| p05 | 0.442 | 0.448 |
| p06 | 0.137 | 0.402 |
| p07 | 0.424 | 0.511 |
| p08 | 0.797 | 0.801 |
| p09 | 0.353 | 0.457 |
| p10 | 1.000 | 1.000 |
| p11 | 1.000 | 1.000 |
| p12 | 1.000 | 1.000 |

Mean 0.519 → **0.607**. Pass at the dev bar 0.4: 7/12 → **10/12**
practice snapshots (+ ex1). Every breakout split improves, none regresses:
quiet 0.238 → 0.387, normal 0.315 → 0.450, viral 0.524 → 0.590, zero
1.000 → 1.000. Every one of the 9 breakout snapshots improves or holds.
Runtime unchanged (~50–114 ms per case vs the 2 s cap); output still
byte-identical on repeat runs (md5-checked on p06).

## Variants considered (in `experiment_young.py`)
- V1 — slope over active days + honest base, no shrinkage: mean 0.567,
  8/12 pass. The core fix alone already helps everywhere.
- V2 — V1 + (k−1)/(k+1) shrinkage: mean **0.607**, 10/12 pass. Chosen.
- V3 — V1 + k/(k+2) shrinkage: mean 0.605, 10/12 pass — nearly identical
  to V2, so the result is not sensitive to the exact shrink form.
- V4 — V1 with median(active) as base: mean 0.562, 7/12 pass. Rejected.

## Caveat (honest)
All variants were selected on the same 12 practice snapshots the original
parameters were tuned on, so the 0.607 mean is mildly optimistic — but the
gain is broad-based (9/9 breakout snapshots improve) rather than driven by
one snapshot, and V2 ≈ V3 shows the shrinkage form is not knife-edge.
The remaining misses are mostly structurally uncatchable: 1-day-old games
and flat-at-snapshot games that only start rising after the snapshot (the
rules say no signal exists for those), plus mature games that grew fast and
then stopped dead after the snapshot.
