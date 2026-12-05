import json, math, statistics
KIT="/home/hatch/workspace/make-fun/roblox-forecast-kit"
def load(p):
    with open(f"{KIT}/examples/input/{p}.in") as f: snap=json.load(f)
    with open(f"{KIT}/examples/reference/{p}.out") as f: ref=json.load(f)
    return snap, ref

# Show daily series of zero-week top candidates vs viral-week breakouts
print("=== ZERO week top candidates (by last3) ===")
for p in ["p10","p11","p12"]:
    snap, ref = load(p)
    top=sorted([g for g in snap["games"] if g["visits"]<25000], key=lambda g:-sum(g["daily_visits"][-3:]))[:4]
    for g in top:
        print(f"  {p} {g['id']} favr={g['favorites']/max(1,g['visits']):.3f} sess={g['avg_session_min']} age={g['days_since_release']} d={g['daily_visits']} out={ref['outcomes'][g['id']]}")
print("=== VIRAL week breakouts (sample) ===")
for p in ["p07","p08","p09"]:
    snap, ref = load(p)
    bo=[g for g in snap["games"] if g["id"] in set(ref["breakouts"])][:5]
    for g in bo:
        print(f"  {p} {g['id']} favr={g['favorites']/max(1,g['visits']):.3f} sess={g['avg_session_min']} age={g['days_since_release']} d={g['daily_visits']} out={ref['outcomes'][g['id']]}")

# shape features: early slope vs late slope, monotonicity
def shape(g):
    d=g["daily_visits"]
    def ls(dd):
        xs=list(range(len(dd))); ys=[math.log(v+1) for v in dd]
        mx=sum(xs)/len(xs); my=sum(ys)/len(ys)
        den=sum((x-mx)**2 for x in xs)
        return sum((x-mx)*(y-my) for x,y in zip(xs,ys))/den if den else 0.0
    early=ls(d[:7]); late=ls(d[7:])
    inc=sum(1 for i in range(1,14) if d[i]>d[i-1])
    return early, late, inc

print("\n=== shape: early slope vs late slope, breakout vs non (high-growth g7>2) ===")
for label, ps in [("BO", [f"p{i:02d}" for i in range(1,10)]), ("NB", [f"p{i:02d}" for i in range(1,10)])]:
    rows=[]
    for p in ps:
        snap, ref = load(p); T=set(ref["breakouts"])
        for g in snap["games"]:
            if g["visits"]>=25000: continue
            d=g["daily_visits"]
            if sum(d[7:])/max(1,sum(d[:7]))<=2: continue
            if (g["id"] in T) != (label=="BO"): continue
            e,l,inc=shape(g); rows.append((e,l,inc))
    print(f"  {label} n={len(rows)} early_slope med={statistics.median(r[0] for r in rows):.3f} late_slope med={statistics.median(r[1] for r in rows):.3f} inc_days med={statistics.median(r[2] for r in rows):.0f} late>early frac={sum(1 for r in rows if r[1]>r[0])/len(rows):.2f}")

print("\n=== zero-week eligible games: same shape stats (all eligible) ===")
for p in ["p10","p11","p12"]:
    snap, ref = load(p)
    rows=[]
    for g in snap["games"]:
        if g["visits"]>=25000: continue
        d=g["daily_visits"]
        if sum(d[7:])/max(1,sum(d[:7]))<=2: continue
        e,l,inc=shape(g); rows.append((e,l,inc))
    print(f"  {p} n={len(rows)} early med={statistics.median(r[0] for r in rows):.3f} late med={statistics.median(r[1] for r in rows):.3f} inc med={statistics.median(r[2] for r in rows):.0f} late>early={sum(1 for r in rows if r[1]>r[0])/len(rows):.2f}")
print("=== breakout weeks: same shape stats (all eligible, high-growth) ===")
for p in ["p01","p04","p07"]:
    snap, ref = load(p)
    rows=[]
    for g in snap["games"]:
        if g["visits"]>=25000: continue
        d=g["daily_visits"]
        if sum(d[7:])/max(1,sum(d[:7]))<=2: continue
        e,l,inc=shape(g); rows.append((e,l,inc))
    print(f"  {p} n={len(rows)} early med={statistics.median(r[0] for r in rows):.3f} late med={statistics.median(r[1] for r in rows):.3f} inc med={statistics.median(r[2] for r in rows):.0f} late>early={sum(1 for r in rows if r[1]>r[0])/len(rows):.2f}")
