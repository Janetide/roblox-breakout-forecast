import json, math, statistics

KIT="/home/hatch/workspace/make-fun/roblox-forecast-kit"
SNAPS=[f"p{i:02d}" for i in range(1,13)]
SPLITS={"quiet":["p01","p02","p03"],"normal":["p04","p05","p06"],"viral":["p07","p08","p09"],"zero":["p10","p11","p12"]}

def load(p):
    with open(f"{KIT}/examples/input/{p}.in") as f: snap=json.load(f)
    with open(f"{KIT}/examples/reference/{p}.out") as f: ref=json.load(f)
    return snap, ref

DATA={p:load(p) for p in SNAPS}

def score(picks, breakouts):
    """official score; breakouts = ordered list (strongest first) or set"""
    T=list(breakouts)
    if len(T)==0:
        return 1.0 if len(picks)==0 else 0.0
    if len(picks)==0: return 0.0
    w=lambda i: 1/math.log2(i+1)
    num=sum(w(i+1) for i,x in enumerate(picks) if x in T)
    den=sum(w(i+1) for i in range(max(len(picks), min(len(T),10))))
    return num/den

def baseline_visits(snap):
    elig=[g for g in snap["games"] if g["visits"]<25000]
    return [g["id"] for g in sorted(elig,key=lambda g:-g["visits"])[:10]]

def baseline_growth(snap):
    elig=[g for g in snap["games"] if g["visits"]<25000]
    def g7(g):
        d=g["daily_visits"]; return sum(d[7:])/max(1,sum(d[:7]))
    return [g["id"] for g in sorted(elig,key=lambda g:-g7(g))[:10]]

# ---------- ranker ----------
def features(g):
    d=g["daily_visits"]
    last3=sum(d[-3:])/3
    prev3=sum(d[-6:-3])/3
    last7=sum(d[7:])/7
    first7=sum(d[:7])/7
    # log-linear slope over last 10 days on log(d+1)
    xs=list(range(10)); ys=[math.log(v+1) for v in d[-10:]]
    mx=sum(xs)/10; my=sum(ys)/10
    den=sum((x-mx)**2 for x in xs)
    s=sum((x-mx)*(y-my) for x,y in zip(xs,ys))/den if den else 0.0
    # spike: peak day share + whether peak is old and recent fell
    mxd=max(d); imax=d.index(mxd)
    spike_share=mxd/max(1,sum(d))
    faded = 1.0 if (imax<=10 and d[-1]<0.5*mxd) else 0.0
    return dict(last3=last3, prev3=prev3, last7=last7, first7=first7, s=s,
                spike_share=spike_share, faded=faded, visits=g["visits"],
                favr=g["favorites"]/max(1,g["visits"]), sess=g["avg_session_min"],
                age=g["days_since_release"], d=d)

def ranker(snap, params):
    P=params
    out=[]
    for g in snap["games"]:
        if g["visits"]>=25000: continue
        f=features(g)
        # growth rate per day, clamped
        r=min(max(f["s"], -0.05), P["gcap"])
        # decay growth toward 0 over 30 days (growth does not last forever)
        proj=0.0; level=f["last3"]
        for t in range(1,31):
            rt=r*(1-P["decay"])**(t-1)
            proj+=level*math.exp(rt*t) if False else level*((1+r*(1-P["decay"])**(t-1))**t)
        # simpler: geometric with decaying rate
        proj=0.0; cur=level
        rate=r
        for t in range(30):
            cur*= (1+rate)
            proj+=cur
            rate*= (1-P["decay"])
        total=f["visits"]+proj
        # quality multiplier from favorites + session
        q=(0.7+min(0.6, f["favr"]*6)) * (0.8+min(0.5, f["sess"]/40.0))
        total*= (1.0 + P["qweight"]*(q-1.0))
        # spike penalty
        if f["faded"]:
            total*= (1.0-P["spike_pen"])
        if f["spike_share"]>0.45 and f["last3"]<0.4*f["d"][f["d"].index(max(f["d"]))]:
            total*= (1.0-P["spike_pen"])
        out.append((total, g["id"]))
    out.sort(reverse=True)
    # list cutoff: only picks with projected total >= list_cut (absolute) or >= frac of top
    top = out[0][0] if out else 0
    if top < P["empty_thresh"]:
        return []
    picks=[gid for tot,gid in out if tot>=P["list_cut"] and tot>=P["list_frac"]*top][:10]
    return picks

def evaluate(fn, name):
    print(f"== {name} ==")
    allscores={}
    for split, ps in SPLITS.items():
        scs=[]; p10s=[]; fps=0; passed04=0
        for p in ps:
            snap, ref = DATA[p]
            picks=fn(snap)
            s=score(picks, ref["breakouts"])
            scs.append(s)
            T=set(ref["breakouts"])
            p10s.append(sum(1 for x in picks if x in T)/max(1,len(picks)) if picks else 0.0)
            if len(T)==0: fps+= (0 if len(picks)==0 else len(picks))
            if s>=0.4: passed04+=1
            print(f"  {p} nbo={len(T):2d} picks={len(picks):2d} score={s:.3f} P@10={p10s[-1]:.2f} {'PASS0.4' if s>=0.4 else ''}")
        allscores[split]=(sum(scs)/len(scs), sum(p10s)/len(p10s), passed04, fps)
        print(f"  [{split}] mean_score={sum(scs)/len(scs):.3f} mean_P@10={sum(p10s)/len(p10s):.3f} pass@0.4={passed04}/{len(ps)} fp_on_zero={fps}")
    return allscores

if __name__=="__main__":
    evaluate(baseline_visits, "BASELINE A: total visits")
    evaluate(baseline_growth, "BASELINE B: last-7 growth rate")
    P=dict(gcap=0.12, decay=0.05, qweight=0.5, spike_pen=0.5, empty_thresh=60000, list_cut=40000, list_frac=0.25)
    evaluate(lambda s: ranker(s,P), "RANKER v1")
