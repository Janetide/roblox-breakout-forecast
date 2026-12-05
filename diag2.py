import json, math, statistics
KIT="/home/hatch/workspace/make-fun/roblox-forecast-kit"
SNAPS=[f"p{i:02d}" for i in range(1,13)]
def load(p):
    with open(f"{KIT}/examples/input/{p}.in") as f: snap=json.load(f)
    with open(f"{KIT}/examples/reference/{p}.out") as f: ref=json.load(f)
    return snap, ref
DATA={p:load(p) for p in SNAPS}

def log_slope(d, days=10):
    dd=d[-days:]; xs=list(range(len(dd))); ys=[math.log(v+1) for v in dd]
    mx=sum(xs)/len(xs); my=sum(ys)/len(ys)
    den=sum((x-mx)**2 for x in xs)
    return sum((x-mx)*(y-my) for x,y in zip(xs,ys))/den if den else 0.0

# Among high-growth games only (g7>2), compare favr/sess for breakout vs not
rows=[]
for p in [f"p{i:02d}" for i in range(1,10)]:
    snap, ref = DATA[p]; T=set(ref["breakouts"])
    for g in snap["games"]:
        if g["visits"]>=25000: continue
        d=g["daily_visits"]
        g7=sum(d[7:])/max(1,sum(d[:7]))
        if g7<=2: continue
        rows.append(dict(bo=g["id"] in T, favr=g["favorites"]/max(1,g["visits"]),
                         sess=g["avg_session_min"], age=g["days_since_release"],
                         last3=sum(d[-3:])/3, slope=log_slope(d), snap=p,
                         outcome=ref["outcomes"][g["id"]]))
bos=[r for r in rows if r["bo"]]; nbs=[r for r in rows if not r["bo"]]
print(f"high-growth (g7>2): n={len(rows)} breakouts={len(bos)} rate={len(bos)/len(rows):.3f}")
for k in ["favr","sess","age","last3","slope"]:
    def q(v,p): return sorted(v)[int(len(v)*p)]
    bv=[r[k] for r in bos]; nv=[r[k] for r in nbs]
    print(f"{k:7s} BO med={statistics.median(bv):8.3f} p25={q(bv,0.25):8.3f} p75={q(bv,0.75):8.3f} | NB med={statistics.median(nv):8.3f} p25={q(nv,0.25):8.3f} p75={q(nv,0.75):8.3f}")

# breakout rate by favr bucket among high-growth
print("\nbreakout rate by favr bucket (high-growth only):")
for lo,hi in [(0,0.03),(0.03,0.05),(0.05,0.07),(0.07,0.09),(0.09,0.12),(0.12,1.0)]:
    sub=[r for r in rows if lo<=r["favr"]<hi]
    if sub: print(f"  favr {lo:.2f}-{hi:.2f}: n={len(sub):3d} bo={sum(r['bo'] for r in sub):2d} rate={sum(r['bo'] for r in sub)/len(sub):.3f}")
print("breakout rate by sess bucket (high-growth only):")
for lo,hi in [(0,8),(8,12),(12,16),(16,20),(20,25),(25,60)]:
    sub=[r for r in rows if lo<=r["sess"]<hi]
    if sub: print(f"  sess {lo}-{hi}: n={len(sub):3d} bo={sum(r['bo'] for r in sub):2d} rate={sum(r['bo'] for r in sub)/len(sub):.3f}")
print("breakout rate by slope bucket (high-growth only):")
for lo,hi in [(-1,0.05),(0.05,0.10),(0.10,0.15),(0.15,0.20),(0.20,0.30),(0.30,2)]:
    sub=[r for r in rows if lo<=r["slope"]<hi]
    if sub: print(f"  slope {lo}-{hi}: n={len(sub):3d} bo={sum(r['bo'] for r in sub):2d} rate={sum(r['bo'] for r in sub)/len(sub):.3f}")
print("breakout rate by last3 bucket (high-growth only):")
for lo,hi in [(0,100),(100,300),(300,600),(600,1000),(1000,2000),(2000,1e9)]:
    sub=[r for r in rows if lo<=r["last3"]<hi]
    if sub: print(f"  last3 {lo}-{hi}: n={len(sub):3d} bo={sum(r['bo'] for r in sub):2d} rate={sum(r['bo'] for r in sub)/len(sub):.3f}")

# What do zero-week high-growth games look like? top candidates by proj in zero weeks: their favr/sess
print("\n--- zero weeks: top-5 by v1 proj, favr/sess ---")
for p in ["p10","p11","p12"]:
    snap, ref = DATA[p]
    def proj(g):
        d=g["daily_visits"]; level=sum(d[-3:])/3
        r=min(max(log_slope(d,10), -0.05), 0.12)
        cur=level; tot=0.0; rate=r
        for t in range(30):
            cur*=(1+rate); tot+=cur; rate*=0.95
        return g["visits"]+tot
    top=sorted([g for g in snap["games"] if g["visits"]<25000], key=lambda g:-proj(g))[:5]
    for g in top:
        print(f"  {p} {g['id']} proj={proj(g):.0f} favr={g['favorites']/max(1,g['visits']):.3f} sess={g['avg_session_min']} age={g['days_since_release']} last3={sum(g['daily_visits'][-3:])/3:.0f} outcome={ref['outcomes'][g['id']]}")
