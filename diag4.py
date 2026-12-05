import json, math
from backtest import DATA, SNAPS
from backtest2 import log_slope

def shape_pass(g, early_min=0.05):
    d=g["daily_visits"]
    nact=sum(1 for v in d if v>0)
    if nact<7: return False
    early=log_slope(d[:7]); late=log_slope(d[7:])
    t3=sum(d[-3:])/max(1,sum(d[-6:-3]))
    peak=max(d); ip=d.index(peak)
    faded = ip<=10 and d[-1] < 0.6*peak
    if d[-1] < d[-2] < d[-3] and d[-3] > 1.5*(sum(d[:11])/11.0):
        faded=True
    return early>early_min and late>0 and t3>=0.8 and not faded

for p in SNAPS:
    snap, ref = DATA[p]
    elig=[g for g in snap["games"] if g["visits"]<25000]
    passed=[g for g in elig if shape_pass(g)]
    bo_pass=[g for g in passed if g["id"] in set(ref["breakouts"])]
    print(f"{p} nbo={len(ref['breakouts']):2d} shape_pass={len(passed):2d} of_which_breakouts={len(bo_pass)}")
    # also looser early_min
    passed2=[g for g in elig if shape_pass(g, 0.02)]
    print(f"    early>0.02: shape_pass={len(passed2)} breakouts={sum(1 for g in passed2 if g['id'] in set(ref['breakouts']))}")
