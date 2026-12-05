import json, math, statistics

def load(p):
    with open(f"/home/hatch/workspace/make-fun/roblox-forecast-kit/examples/input/{p}.in") as f:
        snap = json.load(f)
    with open(f"/home/hatch/workspace/make-fun/roblox-forecast-kit/examples/reference/{p}.out") as f:
        ref = json.load(f)
    return snap, ref

for p in [f"p{i:02d}" for i in range(1,13)]:
    snap, ref = load(p)
    games = snap["games"]
    elig = [g for g in games if g["visits"] < 25000]
    bo = set(ref["breakouts"])
    nbo = len(bo)
    kind = "zero" if nbo==0 else ("viral" if nbo>=11 else ("normal" if nbo>=5 else "quiet"))
    print(f"{p} date={snap['snapshot_date']} games={len(games)} elig={len(elig)} breakouts={nbo} kind~{kind} ref_ranked={len(ref['ranked'])}")
