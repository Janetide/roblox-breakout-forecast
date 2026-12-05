from backtest import DATA, SPLITS, score
from backtest3 import ranker_v3, med_est_g7
P=dict(gcap=0.15, decay=0.05, qw=0.8, sw=0.6, spike_pen=0.4, trend_pen=0.3, empty_thresh=30000, list_cut=40000, list_frac=0.25, new_r=0.0)
from backtest2 import evaluate
evaluate(lambda s: ranker_v3(s,P), "RANKER v3 tuned (#1 config)", verbose=True)
print()
print("med_est_g7 per snapshot (gate threshold 0.89):")
for p in ["p01","p02","p03","p04","p05","p06","p07","p08","p09","p10","p11","p12"]:
    snap, ref = DATA[p]
    print(f"  {p} med_est={med_est_g7(snap):.3f} nbo={len(ref['breakouts'])}")
