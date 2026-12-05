import json, math, statistics

def load(p):
    with open(f"/home/hatch/workspace/make-fun/roblox-forecast-kit/examples/input/{p}.in") as f:
        snap = json.load(f)
    with open(f"/home/hatch/workspace/make-fun/roblox-forecast-kit/examples/reference/{p}.out") as f:
        ref = json.load(f)
    return snap, ref

def feats(g):
    d = g["daily_visits"]
    n = len(d)
    first7 = sum(d[:7])/7
    last7 = sum(d[7:])/7
    last3 = sum(d[-3:])/3
    prev3 = sum(d[-6:-3])/3 if n>=6 else 0
    # linear slope over 14 days (per-day)
    xs = list(range(n)); mx = sum(xs)/n; my = sum(d)/n
    slope = sum((x-mx)*(y-my) for x,y in zip(xs,d)) / max(1e-9, sum((x-mx)**2 for x in xs))
    return dict(
        visits=g["visits"], favr=g["favorites"]/max(1,g["visits"]),
        sess=g["avg_session_min"], age=g["days_since_release"],
        last=d[-1], last3=last3, last7=last7, first7=first7,
        g7=last7/max(1,first7), g3=last3/max(1,prev3),
        slope=slope, slope_rel=slope/max(1,my),
        spike=max(d)/max(1,sum(d)), maxd=max(d),
        recent=last3, proj_flat=g["visits"]+30*last7,
    )

# Collect all eligible games across breakout weeks, tag breakout or not
rows = []
for p in [f"p{i:02d}" for i in range(1,10)]:
    snap, ref = load(p)
    bo = set(ref["breakouts"])
    for g in snap["games"]:
        if g["visits"] >= 25000: continue
        f = feats(g); f["bo"] = g["id"] in bo; f["snap"]=p
        rows.append(f)

bos = [r for r in rows if r["bo"]]
nbs = [r for r in rows if not r["bo"]]
print(f"breakouts={len(bos)} non-breakouts={len(nbs)}")
keys = ["visits","favr","sess","age","last","last3","last7","g7","g3","slope_rel","spike","proj_flat"]
for k in keys:
    bv = sorted(r[k] for r in bos); nv = sorted(r[k] for r in nbs)
    def med(v): return v[len(v)//2]
    print(f"{k:10s} breakout med={med(bv):10.2f} p25={bv[len(bv)//4]:10.2f} p75={bv[3*len(bv)//4]:10.2f} | non-bo med={med(nv):10.2f} p90={nv[int(len(nv)*0.9)]:10.2f}")

# how many non-breakouts exceed breakout medians on key features
print("\n--- sample breakout games (p07 viral) ---")
snap, ref = load("p07")
for g in snap["games"]:
    if g["id"] in set(ref["breakouts"]):
        f = feats(g)
        print(g["id"], "visits",g["visits"],"fav",round(f["favr"],3),"sess",g["avg_session_min"],"age",g["days_since_release"],"daily",g["daily_visits"][:5],"...",g["daily_visits"][-4:], "outcome", ref["outcomes"][g["id"]])
print("\n--- sample NON-breakout eligible games with high last7 (p07) ---")
c=0
for g in sorted([g for g in snap["games"] if g["visits"]<25000], key=lambda g:-sum(g["daily_visits"][7:])):
    if g["id"] in set(ref["breakouts"]): continue
    f=feats(g)
    print(g["id"], "visits",g["visits"],"fav",round(f["favr"],3),"sess",g["avg_session_min"],"age",g["days_since_release"],"last7",round(f["last7"],1),"g7",round(f["g7"],2),"daily",g["daily_visits"][-5:], "outcome", ref["outcomes"][g["id"]])
    c+=1
    if c>=6: break
