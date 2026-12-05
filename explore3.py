import json, math, statistics

def load(p):
    with open(f"/home/hatch/workspace/make-fun/roblox-forecast-kit/examples/input/{p}.in") as f:
        snap = json.load(f)
    with open(f"/home/hatch/workspace/make-fun/roblox-forecast-kit/examples/reference/{p}.out") as f:
        ref = json.load(f)
    return snap, ref

def g7(g):
    d=g["daily_visits"]; return sum(d[7:])/max(1,sum(d[:7]))
def slope_rel(g):
    d=g["daily_visits"]; n=len(d); xs=list(range(n)); mx=sum(xs)/n; my=sum(d)/n
    sl=sum((x-mx)*(y-my) for x,y in zip(xs,d))/max(1e-9,sum((x-mx)**2 for x in xs))
    return sl/max(1,my)
def last3trend(g):
    d=g["daily_visits"]; return sum(d[-3:])/max(1,sum(d[-6:-3]))

# Week-level signals: median g7 over eligible games, fraction with g7>2, median last3trend
for p in [f"p{i:02d}" for i in range(1,13)]:
    snap, ref = load(p)
    elig=[g for g in snap["games"] if g["visits"]<25000]
    med_g7=statistics.median(g7(g) for g in elig)
    frac= sum(1 for g in elig if g7(g)>2)/len(elig)
    med_tr=statistics.median(last3trend(g) for g in elig)
    med_sl=statistics.median(slope_rel(g) for g in elig)
    top = sorted(elig, key=lambda g:-sum(g["daily_visits"][-3:]))[:3]
    print(f"{p} nbo={len(ref['breakouts']):2d} med_g7={med_g7:.2f} frac_g7>2={frac:.2f} med_trend3={med_tr:.2f} med_slope_rel={med_sl:.3f} top3_last3={[sum(g['daily_visits'][-3:]) for g in top]}")

# age<=4 games: breakout rate
print("\n--- new launches (age<=4, eligible) ---")
for p in [f"p{i:02d}" for i in range(1,10)]:
    snap, ref = load(p)
    bo=set(ref["breakouts"])
    new=[g for g in snap["games"] if g["visits"]<25000 and g["days_since_release"]<=4]
    nb=sum(1 for g in new if g["id"] in bo)
    print(f"{p} new={len(new)} breakouts_among_new={nb}")
