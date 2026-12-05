import json, math, statistics
KIT="/home/hatch/workspace/make-fun/roblox-forecast-kit"
SNAPS=[f"p{i:02d}" for i in range(1,13)]
def load(p):
    with open(f"{KIT}/examples/input/{p}.in") as f: snap=json.load(f)
    with open(f"{KIT}/examples/reference/{p}.out") as f: ref=json.load(f)
    return snap, ref
DATA={p:load(p) for p in SNAPS}

def log_slope(d, days=14):
    # log-linear fit on last `days` days, zeros -> log(1)
    dd=d[-days:]
    xs=list(range(len(dd))); ys=[math.log(v+1) for v in dd]
    mx=sum(xs)/len(xs); my=sum(ys)/len(ys)
    den=sum((x-mx)**2 for x in xs)
    return sum((x-mx)*(y-my) for x,y in zip(xs,ys))/den if den else 0.0

def proj(g, gcap=0.12, decay=0.05):
    d=g["daily_visits"]; level=sum(d[-3:])/3
    r=min(max(log_slope(d,10), -0.05), gcap)
    cur=level; tot=0.0; rate=r
    for t in range(30):
        cur*=(1+rate); tot+=cur; rate*=(1-decay)
    return g["visits"]+tot

def featmap(g):
    d=g["daily_visits"]
    return {
      "last3": sum(d[-3:])/3,
      "last7": sum(d[7:])/7,
      "g7": sum(d[7:])/max(1,sum(d[:7])),
      "logslope14": log_slope(d,14),
      "logslope10": log_slope(d,10),
      "proj": proj(g),
      "visits": g["visits"],
      "favr": g["favorites"]/max(1,g["visits"]),
      "sess": g["avg_session_min"],
      "last3_x_g7": (sum(d[-3:])/3)*min(sum(d[7:])/max(1,sum(d[:7])),3),
    }

keys=None
for p in SNAPS:
    snap, ref = DATA[p]
    T=set(ref["breakouts"])
    elig=[g for g in snap["games"] if g["visits"]<25000]
    fm={g["id"]: featmap(g) for g in elig}
    if keys is None: keys=list(next(iter(fm.values())).keys())
    line=f"{p} nbo={len(T):2d} | "
    for k in keys:
        top10=[gid for gid,_ in sorted(fm.items(), key=lambda kv:-kv[1][k])[:10]]
        hits=sum(1 for x in top10 if x in T)
        line+=f"{k}:{hits} "
    print(line)

# distribution of top projected totals: zero vs breakout weeks
print("\n--- top projected totals per snapshot (v1 proj) ---")
for p in SNAPS:
    snap, ref = DATA[p]
    elig=[g for g in snap["games"] if g["visits"]<25000]
    pr=sorted((proj(g) for g in elig), reverse=True)
    print(f"{p} nbo={len(ref['breakouts']):2d} top1={pr[0]:9.0f} top3={pr[2]:9.0f} top5={pr[4]:9.0f} top10={pr[9]:9.0f} median={statistics.median(pr):8.0f}")
