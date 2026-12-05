"""Experiment: fix the young-game branch (nact < 7) of main.project().

Hypothesis (from diag_miss.py): the young branch estimates growth from a
single 2-day ratio min(log(d[-1]/d[-2]), GCAP). On a flat series that ratio
is pure day-to-day noise, so a flat young game with a lucky last-day uptick
gets r = 0.15/day and a 100k-490k projection, crowding out real growers.
The mature branch is protected by min(early, late, overall) slopes; the
young branch has no such guard. Variants below replace the 2-day ratio with
a log-slope over ALL active days, and fix the base level (last3/3 divides
by 3 even when only 1-2 days have visits).
"""
import json
import math
import os
import statistics
import sys

sys.path.insert(0, os.path.expanduser("~/workspace/make-fun/roblox-forecast-build"))
import main as M
sys.path.insert(0, os.path.expanduser("~/workspace/make-fun/roblox-forecast-build"))
from backtest import score, DATA, SNAPS, SPLITS

GCAP, DECAY, QW, SW = M.GCAP, M.DECAY, M.QW, M.SW
SPIKE_PEN, TREND_PEN = M.SPIKE_PEN, M.TREND_PEN


def project_variant(game, mode):
    d = game["daily_visits"]
    n = len(d)
    nact = sum(1 for v in d if v > 0)
    act = [v for v in d if v > 0]
    if nact >= 7:
        # mature branch: unchanged from main.py
        last3 = sum(d[-3:]) / 3.0 if n >= 3 else sum(d) / max(1, n)
        half = n // 2
        r = min(M.log_slope(d[:half]), M.log_slope(d[half:]), M.log_slope(d))
        r = min(max(r, -0.05), GCAP)
        cur = last3
    else:
        # young branch variants
        if mode == "V0":
            last3 = sum(d[-3:]) / 3.0 if n >= 3 else sum(d) / max(1, n)
            if d[-1] > 0 and len(d) >= 2 and d[-2] > 0:
                r = min(math.log(d[-1] / d[-2]), GCAP)
                r = max(r, -0.05)
            elif d[-1] > 0:
                r = M.NEW_R
            else:
                r = -0.05
            cur = last3
        else:
            # base = mean of the last min(3, k) ACTIVE days (V4: median of act)
            if mode == "V4":
                base = statistics.median(act) if act else 0.0
            else:
                tail = act[-3:]
                base = sum(tail) / len(tail) if tail else 0.0
            if len(act) >= 2:
                r = M.log_slope(act)
                r = min(max(r, -0.05), GCAP)
                if mode == "V2":
                    r *= (len(act) - 1) / (len(act) + 1)
                elif mode == "V3":
                    r *= len(act) / (len(act) + 2)
            else:
                r = 0.0
            cur = base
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


def rank_variant(snapshot, mode):
    games = snapshot.get("games", [])
    drift = M.week_drift(games)
    exp = M.expected_breakouts(drift)
    if exp == 0:
        return []
    scored = []
    for g in games:
        if g["visits"] >= 25000:
            continue
        scored.append((project_variant(g, mode), g["id"]))
    if not scored:
        return []
    scored.sort(key=lambda t: (-t[0], t[1]))
    top = scored[0][0]
    if top < M.EMPTY_THRESH:
        return []
    cap = min(10, exp + 1)
    return [gid for tot, gid in scored
            if tot >= M.LIST_CUT and tot >= M.LIST_FRAC * top][:cap]


if __name__ == "__main__":
    # sanity: V0 must reproduce main.project exactly
    for sid in SNAPS:
        snap, _ = DATA[sid]
        for g in snap["games"]:
            a = M.project(g)
            b = project_variant(g, "V0")
            assert abs(a - b) < 1e-6 * max(1, abs(a)), (sid, g["id"], a, b)
    print("V0 == main.project on all practice games: OK")
    for mode in ["V0", "V1", "V2", "V3", "V4"]:
        per = {}
        for sid in SNAPS:
            snap, ref = DATA[sid]
            per[sid] = score(rank_variant(snap, mode), ref["breakouts"])
        means = {k: sum(per[s] for s in v) / len(v) for k, v in SPLITS.items()}
        overall = sum(per.values()) / len(per)
        passed = sum(1 for s in per.values() if s >= 0.4)
        print(f"{mode}: mean={overall:.3f} pass@0.4={passed}/12 "
              f"quiet={means['quiet']:.3f} normal={means['normal']:.3f} "
              f"viral={means['viral']:.3f} zero={means['zero']:.3f}")
        print(f"   per-snapshot: " + " ".join(f"{s}:{per[s]:.3f}" for s in SNAPS))
