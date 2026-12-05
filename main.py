#!/usr/bin/env python3
"""Undervisited Radar: rank the Roblox games under 25k visits most likely to
pass 100k visits within the next 30 days.

Method (fitted on the 12 public practice snapshots, no hidden data used):
- Week gate: the platform's drift shows in the established games (>=25k
  visits).  When their median last-7/first-7 daily-visits ratio is below
  0.89 the week is a no-breakout week: output an empty list (an empty list
  scores 1 there and any pick scores 0).  On the practice set the gate
  separates cleanly: no-breakout weeks 0.84-0.87, quiet weeks 0.92-0.97,
  normal 1.00-1.03, viral 1.20-1.25.
- Per game: sustained growth wins over single-day spikes.  The growth rate
  is the minimum of the log-linear slopes of the first half, second half and
  whole 14-day series (a game must grow in both halves, not just spike
  late), capped at 0.15/day and decayed over the 30-day projection.
  For a new launch with fewer than 7 active days there is no second half to
  check against, so the rate is the log-slope over ALL its active days,
  shrunk toward 0 by (k-1)/(k+1) for k active days (a 1-day-old game has no
  growth evidence: rate 0), and the base level is the mean of its last
  three active days.  The old code took a single 2-day ratio instead, which
  is day-to-day noise on a flat series and gave flat young games 100k+
  projections.  Projected total = visits + 30 days of decaying geometric
  growth from the base level.  Quality (favorites share, session length)
  scales the projection: staying power shows in favorites and session
  length.  Fading spikes (peak days ago and falling) and declining
  last-3-day trends are penalised.
- List length adapts to the week: the platform drift also predicts how many
  games break out (quiet ~2-4, normal ~4-8, viral 11-18), so quiet weeks
  get a short list (a long list dilutes the score when few games break out).
"""
import json
import math
import os
import statistics
import sys

# Tuned on the 12 practice snapshots (grid search, 400 configs).
GCAP = 0.15        # max daily log-growth rate
DECAY = 0.05       # growth rate decays 5% per projected day
QW = 0.8           # favorites-share weight
SW = 0.6           # session-length weight
SPIKE_PEN = 0.4    # multiplier cut for a fading spike
TREND_PEN = 0.3    # multiplier cut for a declining last-3-days trend
EMPTY_THRESH = 30000   # top projected total below this -> empty list
LIST_CUT = 40000       # a pick needs at least this projected total
LIST_FRAC = 0.25       # ... and at least this fraction of the top pick
GATE = 0.89            # median established-game growth below this -> no-breakout week


def log_slope(vals):
    """Slope of a log-linear fit of log(v+1) over the given daily counts."""
    n = len(vals)
    if n < 2:
        return 0.0
    ys = [math.log(v + 1) for v in vals]
    mx = (n - 1) / 2.0
    my = sum(ys) / n
    den = sum((x - mx) ** 2 for x in range(n))
    if den == 0:
        return 0.0
    return sum((x - mx) * (y - my) for x, y in zip(range(n), ys)) / den


def growth_ratio(game):
    d = game["daily_visits"]
    half = len(d) // 2
    first = sum(d[:half])
    last = sum(d[half:])
    return last / max(1, first)


def week_drift(games):
    """Median last-half/first-half growth of established games (>=25k visits).

    Falls back to all games when a snapshot has no established games.
    """
    est = [g for g in games if g["visits"] >= 25000]
    pool = est if est else games
    if not pool:
        return 1.0
    return statistics.median(growth_ratio(g) for g in pool)


def expected_breakouts(drift):
    if drift < GATE:
        return 0
    if drift < 0.97:
        return 3
    if drift < 1.05:
        return 6
    return 12


def project(game):
    """Quality-adjusted projected total visits after 30 days."""
    d = game["daily_visits"]
    n = len(d)
    last3 = sum(d[-3:]) / 3.0 if n >= 3 else sum(d) / max(1, n)
    nact = sum(1 for v in d if v > 0)
    if nact >= 7:
        half = n // 2
        early = log_slope(d[:half])
        late = log_slope(d[half:])
        overall = log_slope(d)
        r = min(early, late, overall)
        r = min(max(r, -0.05), GCAP)
        cur = last3
    else:
        # New launch: few active days, so the growth estimate must use ALL
        # of them, not the last two days alone. A single 2-day ratio on a
        # flat series is day-to-day noise: a flat young game with a lucky
        # last-day uptick used to get r = GCAP and a 100k+ projection,
        # crowding out real growers (19 of the 31 false positives on the
        # practice set were young games). The log-slope over the active days
        # averages the noise out, and the (k-1)/(k+1) shrink pulls the rate
        # toward 0 when it rests on few observations (a 1-day-old game has
        # no growth evidence at all: r = 0). The base level is the mean of
        # the last three active days, not sum(d[-3:])/3, which divided by 3
        # even when only 1-2 days had visits.
        act = [v for v in d if v > 0]
        tail = act[-3:]
        cur = sum(tail) / len(tail) if tail else 0.0
        if len(act) >= 2:
            r = log_slope(act)
            r = min(max(r, -0.05), GCAP)
            r *= (len(act) - 1) / (len(act) + 1)
        else:
            r = 0.0
    proj = 0.0
    rate = r
    for _ in range(30):
        cur *= (1.0 + rate)
        proj += cur
        rate *= (1.0 - DECAY)
    total = game["visits"] + proj
    favr = game["favorites"] / max(1, game["visits"])
    q = 1.0 + QW * (min(favr, 0.12) / 0.12 - 0.5) \
        + SW * (min(game["avg_session_min"], 25) / 25.0 - 0.5)
    total *= max(0.5, q)
    peak = max(d) if d else 0
    ip = d.index(peak) if d else 0
    if ip <= n - 4 and d[-1] < 0.6 * peak:
        total *= (1.0 - SPIKE_PEN)
    if n >= 3 and d[-1] < d[-2] < d[-3] and d[-3] > 1.5 * (sum(d[: max(1, n - 3)]) / max(1, n - 3)):
        total *= (1.0 - SPIKE_PEN)
    if n >= 6:
        t3 = sum(d[-3:]) / max(1, sum(d[-6:-3]))
        if t3 < 0.8:
            total *= (1.0 - TREND_PEN)
    return total


def rank(snapshot):
    games = snapshot.get("games", [])
    drift = week_drift(games)
    exp = expected_breakouts(drift)
    if exp == 0:
        return []
    scored = []
    for g in games:
        if g["visits"] >= 25000:
            continue
        scored.append((project(g), g["id"]))
    if not scored:
        return []
    scored.sort(key=lambda t: (-t[0], t[1]))
    top = scored[0][0]
    if top < EMPTY_THRESH:
        return []
    cap = min(10, exp + 1)
    return [gid for tot, gid in scored
            if tot >= LIST_CUT and tot >= LIST_FRAC * top][:cap]


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    try:
        names = [f for f in os.listdir(in_dir) if f.endswith(".in")]
    except OSError:
        names = []
    if not names:
        return 0
    # Each run is given exactly one case; take the first .in file.
    name = sorted(names)[0]
    case_id = name[:-3]
    try:
        with open(os.path.join(in_dir, name), "r", encoding="utf-8") as f:
            snapshot = json.load(f)
        picks = rank(snapshot)
    except Exception:
        # Never crash a case: an empty list is a valid answer.
        picks = []
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, case_id + ".out"), "w", encoding="utf-8") as f:
        f.write(json.dumps({"ranked": picks}) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
