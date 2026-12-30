"""STOP 해제 조건 장기 검증: 고르기 2015~2019, 확인 2020~2025, 2026년은 제외하고 '스트레스 확인'으로만 따로 표시.
후보·평가 방식은 validate_gate_release.py 와 같다(다음 날 시가 진입, 5일 보유, 비용 0.22%)."""
import json
import numpy as np
from validate_index_levels import D
from validate_gate_release import rules, ev, COST
P = {"고르기15~19": ("2015-01-01", "2020-01-01"), "확인20~25": ("2020-01-01", "2025-12-22"), "제외2026": ("2026-01-01", "2026-12-31")}
rng = np.random.default_rng(7); out = {}


def pval(n, m, per, k=2000):
    d, o, h, l, c, atr = D[n]; t = np.array([i for i in range(60, len(d)-6) if per[0] <= d[i] < per[1]]); f = c[t+5]/o[t+1]-1; a = m[t]
    if not a.any(): return None
    v = f[a].mean(); z = np.array([f[np.roll(a, x)].mean() for x in rng.integers(20, len(a)-20, k)]); return (1+(z >= v).sum())/(k+1)


for n in ("KOSPI", "KOSDAQ"):
    R = rules(n); d, o, h, l, c, atr = D[n]
    for pn, per in P.items():
        b = ev(n, np.ones(len(d), bool), per); out[f"{n}|{pn}|기준선"] = b
        print(f"\n{n} {pn} 기준선 n{b['n']} 승률 {b['win']:.1%} 평균 {b['mean']:+.2%} −5%도달 {b['dd5']:.1%}")
        for k, m in R.items():
            e = ev(n, m, per)
            if not e: continue
            nx, f = -1, []
            for i in range(60, len(d)-6):
                if per[0] <= d[i] < per[1] and m[i] and i > nx: f.append(c[i+5]/o[i+1]-1-COST); nx = i+5
            f = np.array(f); e.update(p=pval(n, m, per), n_ind=len(f), win_ind=float((f > 0).mean()), mean_ind=float(f.mean()), worst=float(f.min())); out[f"{n}|{pn}|{k}"] = e
            print(f"  {k:18} n{e['n']:4} 승률 {e['win']:.1%} ({(e['win']-b['win'])*100:+.1f}) 평균 {e['mean']:+.2%} PF {e['pf']:.2f} −5%도달 {e['dd5']:.1%} p{e['p']:.2f} | 겹침제거 {len(f)}번 {e['win_ind']:.0%} {e['mean_ind']:+.2%} 최악 {e['worst']:+.1%}")
# 이동평균 상태별 다음 날 급락 빈도
sma = lambda c, k: np.array([c[max(0, i-k+1):i+1].mean() for i in range(len(c))])
print("\n이동평균 상태별 다음 날 −2% 이하")
for n in ("KOSPI", "KOSDAQ"):
    d, o, h, l, c, atr = D[n]; a, b = c > sma(c, 20), c > sma(c, 60)
    for pn, per in P.items():
        t = np.array([i for i in range(200, len(d)-1) if per[0] <= d[i] < per[1]]); r = c[t+1]/c[t]-1
        g = {k: [float((r[m[t]] <= -.02).mean()), float((r[m[t]] <= -.03).mean()), int(m[t].sum())] for k, m in {"둘다위": a & b, "20위60아래": a & ~b, "20아래60위": ~a & b, "둘다아래": ~a & ~b, "20위": a, "20아래": ~a, "60위": b, "60아래": ~b}.items()}
        out[f"MA|{n}|{pn}"] = g; print(n, pn, {k: f"{v[0]:.1%}/{v[1]:.1%} ({v[2]})" for k, v in g.items()})
y = {}
for n in ("KOSPI",):
    d, o, h, l, c, atr = D[n]; m = rules(n)["20일 신고가 돌파"]
    for Y in range(2015, 2027):
        e = ev(n, m, (f"{Y}-01-01", f"{Y+1}-01-01")); b = ev(n, np.ones(len(d), bool), (f"{Y}-01-01", f"{Y+1}-01-01")); y[Y] = (e and round(e["win"]*100), round(b["win"]*100), e and round(e["mean"]*100, 2), round(b["mean"]*100, 2), e and e["n"])
print("\n코스피 20일 신고가 연도별 (승률, 기준승률, 평균, 기준평균, n)", y); out["연도별"] = y
json.dump(out, open("data/index_history/release_long_validation.json", "w"), ensure_ascii=False, indent=1, default=float)
