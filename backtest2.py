import json, math, statistics
from backtest import DATA, SNAPS, SPLITS, score

def log_slope(vals):
    xs=list(range(len(vals))); ys=[math.log(v+1) for v in vals]
    mx=sum(xs)/len(xs); my=sum(ys)/len(ys)
    den=sum((x-mx)**2 for x in xs)
    return sum((x-mx)*(y-my) for x,y in zip(xs,ys))/den if den else 0.0

def ranker_v2(snap, P):
    out=[]
    for g in snap["games"]:
        if g["visits"]>=25000: continue
        d=g["daily_visits"]
        nact=sum(1 for v in d if v>0)
        level=sum(d[-3:])/3.0
        if nact>=7:
            first=d[:7]; last=d[7:]
            early=log_slope(first); late=log_slope(last)
            overall=log_slope(d)
            r=min(early, late, overall)
            r=min(max(r, -0.05), P["gcap"])
        else:
            # new launch: momentum from last two days
            if d[-1]>0 and d[-2]>0:
                r=min(math.log(d[-1]/d[-2]), P["gcap"])
                r=max(r, -0.05)
            elif d[-1]>0:
                r=P["new_r"]
            else:
                r=-0.05
            early=late=r
        # projection with decaying growth
        cur=level; proj=0.0; rate=r
        for t in range(30):
            cur*=(1+rate); proj+=cur; rate*=(1-P["decay"])
        total=g["visits"]+proj
        # quality: favorites ratio + session length
        favr=g["favorites"]/max(1,g["visits"])
        q = 1.0 + P["qw"]*(min(favr,0.12)/0.12 - 0.5) + P["sw"]*(min(g["avg_session_min"],25)/25.0 - 0.5)
        total*= max(0.5, q)
        # spike / fade penalties
        peak=max(d); ip=d.index(peak)
        if ip<=10 and d[-1] < 0.6*peak:
            total*= (1.0-P["spike_pen"])
        if d[-1] < d[-2] < d[-3] and d[-3] > 1.5*(sum(d[:11])/11.0):
            total*= (1.0-P["spike_pen"])
        # declining last-3 trend
        t3=sum(d[-3:])/max(1,sum(d[-6:-3]))
        if t3 < 0.8:
            total*= (1.0-P["trend_pen"])
        out.append((total, g["id"]))
    out.sort(reverse=True)
    if not out: return []
    top=out[0][0]
    if top < P["empty_thresh"]:
        return []
    return [gid for tot,gid in out if tot>=P["list_cut"] and tot>=P["list_frac"]*top][:10]

def evaluate(fn, name, verbose=False):
    print(f"== {name} ==")
    tot_pass=0; tot_score=0.0; tot_fp=0
    res={}
    for split, ps in SPLITS.items():
        scs=[]; p10s=[]; fps=0; passed=0
        for p in ps:
            snap, ref = DATA[p]
            picks=fn(snap)
            s=score(picks, ref["breakouts"])
            scs.append(s); tot_score+=s
            T=set(ref["breakouts"])
            p10s.append(sum(1 for x in picks if x in T)/max(1,len(picks)) if picks else 0.0)
            if len(T)==0: fps+= len(picks)
            if s>=0.4: passed+=1; tot_pass+=1
            if verbose: print(f"  {p} nbo={len(T):2d} picks={len(picks):2d} score={s:.3f} P@10={p10s[-1]:.2f}")
        res[split]=(sum(scs)/len(scs), sum(p10s)/len(p10s), passed, fps)
        tot_fp+=fps
        print(f"  [{split}] mean={sum(scs)/len(scs):.3f} P@10={sum(p10s)/len(p10s):.3f} pass@0.4={passed}/{len(ps)} fp={fps}")
    print(f"  TOTAL mean_score={tot_score/12:.3f} pass@0.4={tot_pass}/12 fp={tot_fp}")
    return res

if __name__=="__main__":
    P=dict(gcap=0.12, decay=0.05, qw=0.5, sw=0.3, spike_pen=0.6, trend_pen=0.3, empty_thresh=60000, list_cut=40000, list_frac=0.25, new_r=0.05)
    evaluate(lambda s: ranker_v2(s,P), "RANKER v2 (defaults)", verbose=True)
