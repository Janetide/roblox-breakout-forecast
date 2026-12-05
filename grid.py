import random, itertools, math
from backtest import DATA, SPLITS, score
from backtest3 import ranker_v3, med_est_g7

def total(fn):
    per={}
    tot=0.0
    for split, ps in SPLITS.items():
        scs=[]
        for p in ps:
            snap, ref = DATA[p]
            scs.append(score(fn(snap), ref["breakouts"]))
        per[split]=sum(scs)/len(scs)
        tot+=sum(scs)
    return tot/12, per

random.seed(7)
best=[]
for i in range(400):
    P=dict(
        gcap=random.choice([0.08,0.10,0.12,0.15,0.18]),
        decay=random.choice([0.02,0.03,0.05,0.08,0.12]),
        qw=random.choice([0.0,0.3,0.5,0.8,1.0]),
        sw=random.choice([0.0,0.3,0.6]),
        spike_pen=random.choice([0.4,0.6,0.8]),
        trend_pen=random.choice([0.0,0.3,0.5]),
        empty_thresh=random.choice([30000,60000,100000]),
        list_cut=random.choice([15000,30000,40000,60000,90000]),
        list_frac=random.choice([0.10,0.15,0.25,0.40]),
        new_r=random.choice([0.0,0.05,0.10]),
    )
    m, per = total(lambda s, P=P: ranker_v3(s,P))
    best.append((m, per, P))
best.sort(key=lambda x:-x[0])
for m, per, P in best[:8]:
    print(f"mean={m:.3f} quiet={per['quiet']:.3f} normal={per['normal']:.3f} viral={per['viral']:.3f} zero={per['zero']:.3f} | {P}")
