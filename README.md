# Undervisited Radar — backtest report

![Undervisited Radar](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)
[![Rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/Janetide/roblox-breakout-forecast/rank.svg)](https://make.fun/c/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![Reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/Janetide/roblox-breakout-forecast/reward.svg)](https://make.fun/c/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

Verdict: **GO**. The ranker beats both baselines on all three required splits
(calm, viral, zero-breakout) — and on normal weeks too.

## Program
`main.py` (Python 3.13, ~6.3 KB, ~50 ms per case vs the 2 s cap, deterministic —
identical bytes on repeat runs). Reads the single `<id>.in` from
`MAKEFUN_INPUT_DIR` (default `/input`), writes `{"ranked": [...]}` to
`MAKEFUN_OUTPUT_DIR/<id>.out` (default `/output`). Never crashes: any error
falls back to an empty list.

## Method
1. **Week gate (empty-list rule).** Median last-7/first-7 daily-visits ratio
   of the *established* games (>=25k visits). Below 0.89 → no-breakout week
   → output `[]` (empty scores 1 there, any pick scores 0). Practice values:
   zero weeks 0.84–0.87, quiet 0.92–0.97, normal 1.00–1.03, viral 1.20–1.25.
   Clean separation on all 12 practice snapshots.
2. **Sustained growth, not spikes.** Growth rate = min of the log-linear
   slopes of the first half, second half and whole 14-day series, capped at
   0.15/day, decayed 5%/day over a 30-day projection from the last-3-days
   level. Breakouts grow in *both* halves (median early slope 0.14); traps
   are flat then spike late (median early slope 0.00). For a new launch
   with <7 active days there is no second half to check against, so the
   rate is the log-slope over **all** its active days, shrunk toward 0 by
   (k−1)/(k+1) for k active days (a 1-day-old game: rate 0), and the base
   level is the mean of its last three active days. The old code took a
   single 2-day ratio instead — pure noise on a flat series, which gave
   flat young games 100k+ projections (19 of 31 practice false positives).
   Fixed in the round-2 revision; see REVISION.md.
3. **Quality.** Favorites share (0.8 weight) and session length (0.6):
   among high-growth games the breakout rate rises 0.016 → 0.22 across
   favorites buckets and 0.027 → 0.19 across session buckets.
4. **Spike/fade penalties.** Peak days ago and falling, or three declining
   days after a spike, cut the projection.
5. **Adaptive list length.** The same platform drift predicts how many games
   break out (quiet ~2–4, normal ~4–8, viral 11–18); quiet weeks get a
   short list because a long list dilutes the score when few games break out.

## Backtest (official checker, 13 public examples)
| split | ranker | baseline A (total visits) | baseline B (last-7 growth) |
|---|---|---|---|
| quiet (p01–03) | **0.387** (was 0.238) | 0.046 | 0.048 |
| normal (p04–06) | **0.450** (was 0.315) | 0.073 | 0.069 |
| viral (p07–09) | **0.590** (was 0.524) | 0.064 | 0.076 |
| zero (p10–12) | **1.000** (0 false positives) | 0.000 (30 FP) | 0.000 (30 FP) |

Per snapshot (official score): ex1 1.000, p01 0.195, p02 0.381, p03 0.586,
p04 0.500, p05 0.448, p06 0.402, p07 0.511, p08 0.801, p09 0.457,
p10–p12 1.000. Pass at the dev bar 0.4: 10/12 practice + ex1 (was 7/12).
Mean score 0.607 (was 0.519). Precision@10: quiet 0.31, normal 0.37, viral 0.53.
Round-2 revision (young-game growth estimate) improved every breakout
snapshot; details in REVISION.md.

## Risks / caveats
- The week-gate threshold (0.89) is fitted on 12 practice snapshots; the gap
  (zero max 0.865 vs quiet min 0.919) is real but not huge. A hidden quiet
  week drifting below 0.89 would score 0 (empty on a breakout week); a hidden
  zero week above 0.89 would also score 0. The signal is structural (the
  rules themselves say zero weeks are "slower and weaker still"), so it
  should generalise, but it is the single biggest risk.
- Labels are the kit's own reference outcomes (breakouts + 30-day outcomes),
  not a proxy — no label invention was needed.
- Parameters were grid-searched (400 configs) on the same 12 snapshots, so
  the 0.519 mean is mildly optimistic; the chosen config is the #1 grid
  result and its per-split gains are consistent, not driven by one snapshot.

## Hidden-test expectation (rough)
15 breakout weeks at bars 0.2/0.4/0.6 + 2 zero weeks at bar 1.0. With the
revised practice means (quiet 0.39, normal 0.45, viral 0.59, zero 1.0),
expect roughly 9 of 15 breakout tests passed plus both zero weeks — about
60–70 of 100 points. That should be competitive for a paid place (15 paid,
1st $151) in a field where most entries are baseline-like. (Before the
revision the same estimate was 8–11 of 15, 55–70 points; the revision lifts
the mean but the bar-based expectation moves only a little, because most
of the gain is in the 0.2/0.4-bar range.)

## Files
- `main.py` — the submission program
- `backtest.py`, `backtest2.py`, `backtest3.py`, `grid.py`, `verify_best.py` —
  backtest harness and parameter search
- `diag*.py`, `explore*.py` — data exploration
- `runtest.sh` — end-to-end run of main.py + official checker on all 13 examples
