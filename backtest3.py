import json, math, statistics
from backtest import DATA, SNAPS, SPLITS, score
from backtest2 import ranker_v2, log_slope

def med_est_g7(snap):
    est=[g for g in snap["games"] if g["visits"]>=25000]
    def g7(g):
        d=g["daily_visits"]; return sum(d[7:])/max(1,sum(d[:7]))
    return statistics.median(g7(g) for g in est)

def expected_bo(m):
    if m < 0.89: return 0
    if m < 0.97: return 3
    if m < 1.05: return 6
    return 12

def ranker_v3(snap, P):
    m=med_est_g7(snap)
    exp=expected_bo(m)
    if exp==0:
        return []
    # reuse v2 scoring: recompute scores by calling ranker internals via a trick:
    # ranker_v2 returns picks; instead recompute totals here (copy of v2 scoring)
    out=[]
    for g in snap["games"]:
        if g["visits"]>=25000: continue
        d=g["daily_visits"]
        nact=sum(1 for v in d if v>0)
        level=sum(d[-3:])/3.0
        if nact>=7:
            early=log_slope(d[:7]); late=log_slope(d[7:]); overall=log_slope(d)
            r=min(early, late, overall); r=min(max(r,-0.05), P["gcap"])
        else:
            if d[-1]>0 and d[-2]>0:
                r=min(math.log(d[-1]/d[-2]), P["gcap"]); r=max(r,-0.05)
            elif d[-1]>0: r=P["new_r"]
            else: r=-0.05
        cur=level; proj=0.0; rate=r
        for t in range(30):
            cur*=(1+rate); proj+=cur; rate*=(1-P["decay"])
        total=g["visits"]+proj
        favr=g["favorites"]/max(1,g["visits"])
        q=1.0 + P["qw"]*(min(favr,0.12)/0.12-0.5) + P["sw"]*(min(g["avg_session_min"],25)/25.0-0.5)
        total*=max(0.5,q)
        peak=max(d); ip=d.index(peak)
        if ip<=10 and d[-1]<0.6*peak: total*=(1.0-P["spike_pen"])
        if d[-1]<d[-2]<d[-3] and d[-3]>1.5*(sum(d[:11])/11.0): total*=(1.0-P["spike_pen"])
        t3=sum(d[-3:])/max(1,sum(d[-6:-3]))
        if t3<0.8: total*=(1.0-P["trend_pen"])
        out.append((total,g["id"]))
    out.sort(reverse=True)
    if not out: return []
    top=out[0][0]
    if top < P["empty_thresh"]: return []
    cap=min(10, exp+1)
    return [gid for tot,gid in out if tot>=P["list_cut"] and tot>=P["list_frac"]*top][:cap]

def evaluate(fn, name, verbose=False):
    print(f"== {name} ==")
    tot_pass=0; tot_score=0.0; tot_fp=0
    for split, ps in SPLITS.items():
        scs=[]; p10s=[]; fps=0; passed=0
        for p in ps:
            snap, ref = DATA[p]
            picks=fn(snap)
            s=score(picks, ref["breakouts"])
            scs.append(s); tot_score+=s
            T=set(ref["breakouts"])
            p10s.append(sum(1 for x in picks if x in T)/max(1,len(picks)) if picks else 0.0)
            if len(T)==0: fps+=len(picks)
            if s>=0.4: passed+=1; tot_pass+=1
            if verbose: print(f"  {p} nbo={len(T):2d} med_est={med_est_g7(snap):.3f} picks={len(picks):2d} score={s:.3f} P@10={p10s[-1]:.2f}")
        tot_fp+=fps
        print(f"  [{split}] mean={sum(scs)/len(scs):.3f} P@10={sum(p10s)/len(p10s):.3f} pass@0.4={passed}/{len(ps)} fp={fps}")
    print(f"  TOTAL mean_score={tot_score/12:.3f} pass@0.4={tot_pass}/12 fp={tot_fp}")
    return tot_score/12, tot_pass, tot_fp

if __name__=="__main__":
    P=dict(gcap=0.12, decay=0.05, qw=0.5, sw=0.3, spike_pen=0.6, trend_pen=0.3, empty_thresh=60000, list_cut=40000, list_frac=0.25, new_r=0.05)
    evaluate(lambda s: ranker_v3(s,P), "RANKER v3 (week gate + adaptive length)", verbose=True)
