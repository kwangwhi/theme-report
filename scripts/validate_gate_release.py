"""STOP→LIMITED 해제 조건 후보 검증 (지수 일봉만 사용)
신호: t일 종가로 판단, t+1일 시가 진입. 미리 정한 후보 9개만 비교하고, 앞 1년에서 고른 뒤 뒤 1년에서 확인한다.
평가: 5일 보유 상승 비율·평균(비용 0.22% 차감), 5일 안 최대 하락 −5% 이하 비율. 기준선: 같은 기간 모든 날."""
import json
import numpy as np
from validate_index_levels import D, DEV, TEST
COST = .0022
sma = lambda c, k: np.array([c[max(0, i-k+1):i+1].mean() for i in range(len(c))])


def rules(n):
    d, o, h, l, c, atr = D[n]; a, b = sma(c, 20), sma(c, 60); r = np.r_[0, c[1:]/c[:-1]-1]
    up = c > a; p = lambda x, k: np.r_[np.zeros(k, bool), x[:-k]]
    vol = np.array([r[max(0, i-9):i+1].std() for i in range(len(c))]); vm = np.array([np.median(vol[max(0, i-59):i+1]) for i in range(len(c))])
    slope = a > np.r_[a[:5], a[:-5]]; hi20 = np.array([h[max(0, i-20):i].max() if i else 9e9 for i in range(len(c))])
    return {"20일선 위 마감": up, "20일선 위 2일 연속": up & p(up, 1), "20일선 위 3일 연속": up & p(up, 1) & p(up, 2),
            "20·60일선 둘 다 위": up & (c > b), "20일선 위 + 20일선 상승": up & slope, "20일선 위 + 변동성 낮음": up & (vol < vm),
            "20일선 새로 회복한 날": up & ~p(up, 1), "20일 신고가 돌파": c > hi20, "급락(−3%↓) 다음날 반등 노림": r <= -.03}


def ev(n, m, per):
    d, o, h, l, c, atr = D[n]
    t = np.array([i for i in range(60, len(d)-6) if per[0] <= d[i] < per[1] and m[i]], int)
    if len(t) == 0: return None
    f = c[t+5]/o[t+1]-1-COST; dd = np.array([l[i+1:i+6].min()/o[i+1]-1 for i in t]); g = f[f > 0].sum(); s = -f[f <= 0].sum()
    return dict(n=len(t), win=(f > 0).mean(), mean=f.mean(), pf=g/s if s else None, dd5=(dd <= -.05).mean())


def test(n, m, per, base):
    """원형 이동으로 평균 수익 차이가 우연인지"""
    d, o, h, l, c, atr = D[n]; T = np.array([i for i in range(60, len(d)-6) if per[0] <= d[i] < per[1]]); f = c[T+5]/o[T+1]-1; a = m[T]
    v = f[a].mean(); s = np.array([f[np.roll(a, k)].mean() for k in range(6, len(a)-6)]); return (1+(s >= v).sum())/(len(s)+1)


if __name__ == "__main__":
    out = {}
    for n in ("KOSPI", "KOSDAQ"):
        R = rules(n)
        for pn, per in (("앞1년", DEV), ("뒤1년", TEST)):
            al = np.ones(len(D[n][0]), bool); b = ev(n, al, per); print(f"\n{n} {pn} | 기준선(모든 날) n{b['n']} 승률 {b['win']:.0%} 평균 {b['mean']:+.2%} PF {b['pf']:.2f} −5%도달 {b['dd5']:.0%}")
            out[f"{n}_{pn}_기준선"] = b
            for k, m in R.items():
                e = ev(n, m, per)
                if not e: print(f"  {k}: 없음"); continue
                q = test(n, m, per, b); e["p"] = q; out[f"{n}_{pn}_{k}"] = e
                print(f"  {k:18} n{e['n']:4} 승률 {e['win']:.0%} ({(e['win']-b['win'])*100:+.0f}) 평균 {e['mean']:+.2%} PF {e['pf'] or 0:.2f} −5%도달 {e['dd5']:.0%} p{q:.2f}")
    json.dump(out, open("data/index_history/gate_release_validation.json", "w"), ensure_ascii=False, indent=1, default=float)
    # 겹침 제거: 신호 뒤 5일은 새 신호를 세지 않음 / 합산 p(연도별로 이동)
    print("\n겹침 제거(5일에 한 번만 진입)"); rng = np.random.default_rng(1)
    for n in ("KOSPI", "KOSDAQ"):
        d, o, h, l, c, atr = D[n]
        for k in ("20일 신고가 돌파", "20일선 위 3일 연속", "20·60일선 둘 다 위"):
            m = rules(n)[k]; tot = []
            for pn, per in (("앞1년", DEV), ("뒤1년", TEST)):
                nx, f = -1, []
                for i in range(60, len(d)-6):
                    if per[0] <= d[i] < per[1] and m[i] and i > nx: f.append(c[i+5]/o[i+1]-1-COST); nx = i+5
                f = np.array(f); tot.append(f); print(n, k, pn, f"진입 {len(f)}번 상승 {(f>0).sum()} = {(f>0).mean():.0%} 평균 {f.mean():+.2%} 최악 {f.min():+.1%}")
            T = [np.array([i for i in range(60, len(d)-6) if q[0] <= d[i] < q[1]]) for q in (DEV, TEST)]
            F = [c[t+5]/o[t+1]-1 for t in T]; A = [m[t] for t in T]; st = lambda s: np.mean([f[np.roll(a, x)].mean()-f.mean() for f, a, x in zip(F, A, s)])
            v = st((0, 0)); z = np.array([st((rng.integers(6, len(A[0])-6), rng.integers(6, len(A[1])-6))) for _ in range(4000)]); print("   두 해 합산 p =", round((1+(z >= v).sum())/4001, 3))
    d, o, h, l, c, atr = D["KOSPI"]; i = int(np.argmax(h[-20:])); print("1/4 기준 코스피 20일 고가", h[-20:].max(), d[-20:][i], f"{h[-20:].max()/c[-1]-1:+.1%}", "코스닥", D["KOSDAQ"][2][-20:].max())
