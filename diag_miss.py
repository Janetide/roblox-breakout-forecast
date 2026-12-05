"""Diagnose misses/false positives of main.py on the 12 practice snapshots."""
import json
import os
import sys

sys.path.insert(0, os.path.expanduser("~/workspace/make-fun/roblox-forecast-build"))
import main as M

KIT = os.path.expanduser("~/workspace/make-fun/roblox-forecast-kit/examples")
REF = os.path.join(KIT, "reference")
INP = os.path.join(KIT, "input")

for sid in [f"p{i:02d}" for i in range(1, 13)]:
    snap = json.load(open(os.path.join(INP, sid + ".in")))
    ref = json.load(open(os.path.join(REF, sid + ".out")))
    games = {g["id"]: g for g in snap["games"]}
    drift = M.week_drift(snap["games"])
    picks = M.rank(snap)
    br = ref["breakouts"]
    print(f"== {sid} drift={drift:.3f} exp={M.expected_breakouts(drift)} picks={len(picks)} "
          f"breakouts={len(br)} hit={len(set(picks) & set(br))}")
    for bid in br:
        if bid in picks:
            continue
        g = games[bid]
        d = g["daily_visits"]
        nact = sum(1 for v in d if v > 0)
        proj = M.project(g)
        # where would it rank among eligible?
        elig = [(M.project(x), x["id"]) for x in snap["games"] if x["visits"] < 25000]
        elig.sort(key=lambda t: (-t[0], t[1]))
        pos = [i for i, (_, gid) in enumerate(elig) if gid == bid]
        top = elig[0][0] if elig else 0
        reason = []
        if proj < M.LIST_CUT:
            reason.append(f"below LIST_CUT {M.LIST_CUT}")
        if proj < M.LIST_FRAC * top:
            reason.append(f"below FRAC*top ({M.LIST_FRAC*top:.0f})")
        if pos and pos[0] >= min(10, M.expected_breakouts(drift) + 1):
            reason.append(f"beyond cap pos={pos[0]}")
        print(f"  MISS {bid}: visits={g['visits']} nact={nact} fav={g['favorites']} "
              f"sess={g['avg_session_min']} proj={proj:.0f} rankpos={pos[0] if pos else '-'} "
              f"early={M.log_slope(d[:7]):.2f} late={M.log_slope(d[7:]):.2f} "
              f"overall={M.log_slope(d):.2f} last3={sum(d[-3:])/3:.0f} "
              f"reason={'; '.join(reason) if reason else 'in list? no'}")
    for pid in picks:
        if pid not in br:
            g = games[pid]
            d = g["daily_visits"]
            print(f"  FP {pid}: visits={g['visits']} nact={sum(1 for v in d if v > 0)} "
                  f"proj={M.project(g):.0f} outcome30d={ref['outcomes'].get(pid)} "
                  f"early={M.log_slope(d[:7]):.2f} late={M.log_slope(d[7:]):.2f} "
                  f"fav={g['favorites']/max(1,g['visits']):.2f} sess={g['avg_session_min']}")
