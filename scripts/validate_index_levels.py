"""
지지·저항 자동 규칙 검증 (미래 정보 미사용)

t일 종가까지의 일봉으로 가장 가까운 지지·저항 구간을 정하고, t+1일에 닿았을 때 종가로 지켰는지 본다.
비교 기준(무작위선): 같은 지수·같은 기간의 '종가와의 거리(ATR 단위)'와 구간 폭을 날짜끼리 뒤섞은 선.
  → 거리 분포가 같으므로, 규칙이 고른 '가격 자체'에 의미가 있는지만 비교된다.
앞 1년(개발)에서 설정을 고르고, 뒤 1년(확인)에서 한 번만 평가한다.
"""
import json
import numpy as np

NAMES = ("KOSPI", "KOSDAQ", "KOSPI200")
DEV = ("2024-12-30", "2025-12-30")
TEST = ("2025-12-30", "2026-12-30")
GRID = [(w, tol, lb) for w in (2, 3, 5) for tol in (.005, .008, .012) for lb in (40, 60, 120)]
BASE = (2, .008, 60)
rng = np.random.default_rng(20261230)


def load(n):
    b = json.load(open(f"data/index_history/{n}.json"))["bars"]
    d = sorted(b); a = np.array([b[x][:4] for x in d]); o, h, l, c = a.T
    pc = np.r_[c[0], c[:-1]]; tr = np.maximum(h, pc) - np.minimum(l, pc)
    atr = np.array([tr[max(0, i-13):i+1].mean() for i in range(len(c))])
    return d, o, h, l, c, atr


D = {n: load(n) for n in NAMES}


def zones(h, l, c, t, w, tol, lb):
    s = max(0, t-lb+1); p = []
    for i in range(s+w, t-w+1):                       # 뒤 w일까지 확인된 고점·저점만
        if h[i] == h[i-w:i+w+1].max(): p.append(h[i])
        if l[i] == l[i-w:i+w+1].min(): p.append(l[i])
    g = []
    for x in sorted(p):
        if g and x-g[-1][0] <= tol*g[-1][0]: g[-1].append(x)
        else: g.append([x])
    z = [(q[0], q[-1]) for q in g]
    sup = max((q for q in z if q[1] < c[t]), key=lambda q: q[1], default=None)
    res = min((q for q in z if q[0] > c[t]), key=lambda q: q[0], default=None)
    return sup, res


def events(n, prm, per):
    d, o, h, l, c, atr = D[n]; S, R = [], []
    for t in range(len(d)-1):
        if not (per[0] <= d[t] < per[1]): continue
        s, r = zones(h, l, c, t, *prm)
        if s: S.append((t, (c[t]-s[1])/atr[t], (s[1]-s[0])/atr[t]))
        if r: R.append((t, (r[0]-c[t])/atr[t], (r[1]-r[0])/atr[t]))
    return S, R


def score(n, ev, side, dist=None, wid=None):
    d, o, h, l, c, atr = D[n]
    t = np.array([e[0] for e in ev]); x = np.array([e[1] for e in ev]) if dist is None else dist
    q = np.array([e[2] for e in ev]) if wid is None else wid
    if side == "S":
        near = c[t]-x*atr[t]; far = near-q*atr[t]; touch = l[t+1] <= near; hold = c[t+1] >= far
    else:
        near = c[t]+x*atr[t]; far = near+q*atr[t]; touch = h[t+1] >= near; hold = c[t+1] <= far
    return int(touch.sum()), int((touch & hold).sum())


def run(prm, per, names=NAMES, n_sim=0):
    out = {}
    for side in "SR":
        ev = {n: events(n, prm, per)["SR".index(side)] for n in names}
        T = H = 0
        for n in names:
            a, b = score(n, ev[n], side); T += a; H += b
        r = {"touch": T, "hold": H, "rate": H/T if T else None}
        if n_sim:
            sim = []
            for _ in range(n_sim):
                a = b = 0
                for n in names:
                    e = ev[n]; k = rng.permutation(len(e))
                    x = np.array([e[i][1] for i in k]); q = np.array([e[i][2] for i in k])
                    u, v = score(n, e, side, x, q); a += u; b += v
                sim.append(b/a)
            sim = np.array(sim); r.update(rand=sim.mean(), lo=np.quantile(sim, .025), hi=np.quantile(sim, .975), p=(1+(sim >= r["rate"]).sum())/(n_sim+1))
        out[side] = r
    return out


def show(tag, r):
    for s, k in (("S", "지지"), ("R", "저항")):
        x = r[s]; print(f"  {tag} {k}: 닿음 {x['touch']} 지킴 {x['hold']} = {x['rate']:.1%} | 무작위 {x['rand']:.1%} [{x['lo']:.1%}~{x['hi']:.1%}] p={x['p']:.3f}")


if __name__ == "__main__":
    print("설정별 (개발 1년, 3지수 합산): 규칙-무작위 차이")
    best = []
    for g in GRID:
        r = run(g, DEV, n_sim=300)
        best.append((np.mean([r[s]["rate"]-r[s]["rand"] for s in "SR"]), g, r))
    best.sort(key=lambda x: -x[0])
    for u, g, r in best[:3]+best[-2:]: print(" ", g, f"{u:+.1%}", r["S"]["touch"], r["R"]["touch"])
    sel = best[0][1]
    res = {"selected": sel, "base": BASE}
    for tag, g in (("견본 규칙", BASE), ("개발기간 최고 설정", sel)):
        for pn, per in (("개발", DEV), ("확인", TEST)):
            r = run(g, per, n_sim=2000); print(tag, g, pn); show("합산", r); res[f"{tag}_{pn}"] = r
        for n in NAMES:
            r = run(g, TEST, (n,), 2000); show(n+" 확인", r); res[f"{tag}_확인_{n}"] = r
    # 종가 이탈 이후: 지지 구간을 종가로 깬 다음 1·5일 수익률 / 20일선 위·아래
    print("\n확인·개발 2년 전체: 이후 수익률 평균, 중앙값, 하루 변동성")
    ext = {}
    for n in NAMES:
        d, o, h, l, c, atr = D[n]; brk, all_, up, dn = [], [], [], []
        ma = np.array([c[max(0, i-19):i+1].mean() for i in range(len(c))])
        for t in range(len(d)-6):
            if not (DEV[0] <= d[t] < TEST[1]): continue
            s, _ = zones(h, l, c, t, *BASE); f5 = c[t+6]/c[t+1]-1
            all_.append(f5)
            if s and c[t+1] < s[0]: brk.append(f5)
            (up if c[t] > ma[t] else dn).append((c[t+1]/c[t]-1, c[t+5]/c[t]-1))
        up, dn = np.array(up), np.array(dn)
        ext[n] = dict(break_n=len(brk), break5=float(np.mean(brk)), all5=float(np.mean(all_)), up_n=len(up), dn_n=len(dn), up5=float(up[:, 1].mean()), dn5=float(dn[:, 1].mean()), up_sd=float(up[:, 0].std()), dn_sd=float(dn[:, 0].std()), up_big=float((up[:, 0] <= -.03).mean()), dn_big=float((dn[:, 0] <= -.03).mean()))
        print(n, {k: (v if isinstance(v, int) else round(v*100, 2)) for k, v in ext[n].items()})
    res["ext"] = ext
    json.dump(res, open("data/index_history/level_validation.json", "w"), ensure_ascii=False, indent=1, default=float)
