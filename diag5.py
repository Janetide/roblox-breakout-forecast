import json, math, statistics
from backtest import DATA, SNAPS

for p in SNAPS:
    snap, ref = DATA[p]
    games=snap["games"]
    # platform daily totals (all games)
    plat=[sum(g["daily_visits"][i] for g in games) for i in range(14)]
    plat_g7=sum(plat[7:])/max(1,sum(plat[:7]))
    # established games only (visits>=25000)
    est=[g for g in games if g["visits"]>=25000]
    est_daily=[sum(g["daily_visits"][i] for g in est) for i in range(14)]
    est_g7=sum(est_daily[7:])/max(1,sum(est_daily[:7]))
    # median per-game growth among established
    def g7(g):
        d=g["daily_visits"]; return sum(d[7:])/max(1,sum(d[:7]))
    med_est=statistics.median(g7(g) for g in est)
    med_elig=statistics.median(g7(g) for g in games if g["visits"]<25000)
    # platform total last3 vs first3
    plat_tr=sum(plat[-3:])/max(1,sum(plat[:3]))
    print(f"{p} nbo={len(ref['breakouts']):2d} plat_g7={plat_g7:.3f} est_g7={est_g7:.3f} med_est_g7={med_est:.3f} med_elig_g7={med_elig:.3f} plat_trend3={plat_tr:.3f}")
