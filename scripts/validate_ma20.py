"""20일선 위/아래에서 다음 날 급락(−3% 이하) 빈도와 5일 수익률 — 개발 1년·확인 1년 분리. 비교: 날짜를 통째로 밀어(원형 이동) 만든 무작위."""
import json
import numpy as np
from validate_index_levels import D, DEV, TEST, NAMES
out = {}
for n in NAMES:
    d, o, h, l, c, atr = D[n]
    ma = np.array([c[max(0, i-19):i+1].mean() for i in range(len(c))]); ab = c > ma
    for pn, per in (("개발", DEV), ("확인", TEST)):
        t = np.array([i for i in range(len(d)-5) if per[0] <= d[i] < per[1]])
        r1 = c[t+1]/c[t]-1; r5 = c[t+5]/c[t]-1; a = ab[t]
        big = r1 <= -.03; up3 = r1 >= .03
        f = lambda m: (big[~m].mean()-big[m].mean(), r5[m].mean()-r5[~m].mean(), r1[~m].std()/r1[m].std())
        v = f(a); s = np.array([f(np.roll(a, k)) for k in range(10, len(a)-10)])
        p = [(1+(s[:, j] >= v[j]).sum())/(len(s)+1) for j in range(3)]
        out[f"{n}_{pn}"] = x = dict(above=int(a.sum()), below=int((~a).sum()), big_above=big[a].mean(), big_below=big[~a].mean(), up3_above=up3[a].mean(), up3_below=up3[~a].mean(), r5_above=r5[a].mean(), r5_below=r5[~a].mean(), sd_ratio=v[2], p_big=p[0], p_r5=p[1], p_sd=p[2])
        print(n, pn, f"위 {x['above']}일 아래 {x['below']}일 | −3%↓ 위 {x['big_above']:.1%} 아래 {x['big_below']:.1%} (p {p[0]:.2f}) | +3%↑ 위 {x['up3_above']:.1%} 아래 {x['up3_below']:.1%} | 5일 위 {x['r5_above']:+.2%} 아래 {x['r5_below']:+.2%} (p {p[1]:.2f}) | 변동성비 {v[2]:.2f} (p {p[2]:.2f})")
json.dump(out, open("data/index_history/ma20_validation.json", "w"), ensure_ascii=False, indent=1, default=float)
