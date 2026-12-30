"""60일선 검증 (20일선과 같은 방법, 앞 1년·뒤 1년 분리)
1) 위/아래에서 다음 날 −3% 이하 급락 빈도, 5일 수익률, 변동성  2) 60일선에 닿았을 때 종가로 지키는지(무작위선 비교)
3) 20일선과 60일선을 함께 볼 때  4) 위아래로 바뀐 횟수"""
import json
import numpy as np
from validate_index_levels import D, DEV, TEST, NAMES
rng = np.random.default_rng(60)
P = (("앞1년", DEV), ("뒤1년", TEST)); out = {}
sma = lambda c, k: np.array([c[max(0, i-k+1):i+1].mean() for i in range(len(c))])
for k in (60, 20):
    print(f"\n[{k}일선] 위/아래")
    for n in NAMES:
        d, o, h, l, c, atr = D[n]; ma = sma(c, k); ab = c > ma
        for pn, per in P:
            t = np.array([i for i in range(len(d)-5) if per[0] <= d[i] < per[1]])
            r1 = c[t+1]/c[t]-1; r5 = c[t+5]/c[t]-1; a = ab[t]; big = r1 <= -.03; up3 = r1 >= .03
            f = lambda m: np.array([big[~m].mean()-big[m].mean(), r5[m].mean()-r5[~m].mean(), r1[~m].std()/r1[m].std()])
            v = f(a); s = np.array([f(np.roll(a, j)) for j in range(10, len(a)-10)]); p = (1+(s >= v).sum(0))/(len(s)+1)
            sw = int((a[1:] != a[:-1]).sum())
            out[f"MA{k}_{n}_{pn}"] = dict(above=int(a.sum()), below=int((~a).sum()), n_big_above=int(big[a].sum()), n_big_below=int(big[~a].sum()), big_above=big[a].mean(), big_below=big[~a].mean(), up3_above=up3[a].mean(), up3_below=up3[~a].mean(), r5_above=r5[a].mean(), r5_below=r5[~a].mean(), sd_ratio=v[2], p_big=p[0], p_r5=p[1], p_sd=p[2], switches=sw)
            print(f"{n:9}{pn} 위{a.sum():4}일 아래{(~a).sum():4}일 | 급락 위 {big[a].mean():.1%}({big[a].sum()}) 아래 {big[~a].mean():.1%}({big[~a].sum()}) p{p[0]:.2f} | 급등 {up3[a].mean():.1%}/{up3[~a].mean():.1%} | 5일 {r5[a].mean():+.2%}/{r5[~a].mean():+.2%} p{p[1]:.2f} | 변동비 {v[2]:.2f} p{p[2]:.2f} | 전환 {sw}회")
print("\n[닿았을 때 종가로 지킴] 규칙 vs 무작위(거리 뒤섞기)")
for k in (60, 20):
    for pn, per in P:
        for side in ("지지", "저항"):
            T = H = 0; sims = np.zeros((2000, 2))
            for n in NAMES:
                d, o, h, l, c, atr = D[n]; ma = sma(c, k)
                t = np.array([i for i in range(len(d)-1) if per[0] <= d[i] < per[1] and ((c[i] > ma[i]) == (side == "지지"))])
                x = np.abs(c[t]-ma[t])/atr[t]
                def sc(x):
                    if side == "지지": q = c[t]-x*atr[t]; to = l[t+1] <= q; ho = c[t+1] >= q
                    else: q = c[t]+x*atr[t]; to = h[t+1] >= q; ho = c[t+1] <= q
                    return to.sum(), (to & ho).sum()
                a, b = sc(x); T += a; H += b
                for j in range(2000): sims[j] += sc(rng.permutation(x))
            r = sims[:, 1]/np.maximum(sims[:, 0], 1); p = (1+(r >= H/T).sum())/2001
            out[f"touch_MA{k}_{side}_{pn}"] = dict(touch=int(T), hold=int(H), rate=H/T, rand=r.mean(), p=p)
            print(f"{k}일선 {side} {pn}: {H}/{T} = {H/T:.1%} | 무작위 {r.mean():.1%} [{np.quantile(r,.025):.1%}~{np.quantile(r,.975):.1%}] p{p:.2f}")
print("\n[20·60 조합] 다음 날 −3% 이하 비율 (날수)")
for n in NAMES:
    d, o, h, l, c, atr = D[n]; a, b = c > sma(c, 20), c > sma(c, 60)
    for pn, per in P:
        t = np.array([i for i in range(len(d)-1) if per[0] <= d[i] < per[1]]); big = c[t+1]/c[t]-1 <= -.03; g = {}
        for lab, m in (("둘다위", a[t] & b[t]), ("20위60아래", a[t] & ~b[t]), ("20아래60위", ~a[t] & b[t]), ("둘다아래", ~a[t] & ~b[t])):
            g[lab] = (float(big[m].mean()) if m.sum() else None, int(m.sum()))
        out[f"combo_{n}_{pn}"] = g; print(n, pn, {x: (f"{y[0]:.1%}" if y[0] is not None else "-", y[1]) for x, y in g.items()})
json.dump(out, open("data/index_history/ma60_validation.json", "w"), ensure_ascii=False, indent=1, default=float)
