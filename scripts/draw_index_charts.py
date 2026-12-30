"""
지수 자동 차트 3장 (코스피·코스닥·코스피200) — 매매에 쓰는 순서로 배치
1 게이트·STOP선까지 거리  2 하루 평균 변동폭  3 20·60일선 상태와 과거 급락 빈도  4 참고 가격
자료: data/index_history (정규장 확정 일봉), 게이트: 가장 최근 blog/state
지지·저항 자동선과 파동은 검증 탈락/검증 불가라 넣지 않는다.
사용: python scripts/draw_index_charts.py  → assets/charts/날짜/auto_{kospi,kosdaq,kospi200}.png
"""
import glob
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle

plt.rcParams["font.family"] = ["Noto Sans CJK KR", "Noto Sans CJK JP"]
plt.rcParams["axes.unicode_minus"] = False
UP, DN, BG, PN, FG, MU, LN = "#e5383b", "#3a86ff", "#10141f", "#1a2030", "#eef1f6", "#98a2b3", "#2c3447"
GR, YE, PK = "#52d08a", "#ffb703", "#ff5c9a"
KR = {"KOSPI": "코스피", "KOSDAQ": "코스닥", "KOSPI200": "코스피200"}
STOP_LINE = {"KOSPI": json.load(open("blog/gate_rules.json", encoding="utf-8"))["kospi_close_below"]}  # blog/gate_rules.json
N = 120


def gate():
    for f in sorted(glob.glob("blog/state/2*.json"), reverse=True):
        g = json.load(open(f, encoding="utf-8")).get("gate")
        if isinstance(g, dict) and g.get("level"):
            return g["level"], os.path.basename(f)[:10]
    return "확인 필요", "-"


def m(t):
    return t.replace("-", "−")


def draw(key, combo, lv, gd):
    b = json.load(open(f"data/index_history/{key}.json", encoding="utf-8"))["bars"]
    d = sorted(b); a = np.array([b[x] for x in d]); o, h, l, c, v = a.T
    ma = {k: np.convolve(c, np.ones(k)/k, "valid") for k in (20, 60, 200)}
    ma = {k: np.r_[np.full(k-1, np.nan), x] for k, x in ma.items()}
    pc = np.r_[c[0], c[:-1]]; atr = (np.maximum(h, pc)-np.minimum(l, pc))[-14:].mean()
    last, ch = c[-1], (c[-1]/c[-2]-1)*100; s = len(c)-N; X = np.arange(N)
    fig = plt.figure(figsize=(19.2, 10.8), facecolor=BG)
    T = lambda x, y, t, q=FG, z=15, w="normal", **k: fig.text(x, y, t, color=q, fontsize=z, weight=w, **k)
    T(.03, .94, KR[key], z=30, w="bold"); T(.145, .94, f"{last:,.2f}", z=30, w="bold")
    T(.255, .94, m(f"{ch:+.2f}%"), UP if ch > 0 else DN, 30, "bold"); T(.03, .905, f"{d[-1]} 정규장 종가 · 최근 {N}거래일", MU, 14)
    ax = fig.add_axes([.045, .24, .615, .64], facecolor=PN); vx = fig.add_axes([.045, .07, .615, .14], facecolor=PN)
    for i in range(N):
        j = s+i; q = UP if c[j] >= o[j] else DN
        if c[j] < ma[20][j]: ax.axvspan(i-.5, i+.5, color=DN, alpha=.09, lw=0)
        ax.plot([i, i], [l[j], h[j]], color=q, lw=1.2, zorder=3)
        ax.add_patch(Rectangle((i-.35, min(o[j], c[j])), .7, max(abs(c[j]-o[j]), last*.0004), color=q, zorder=3))
        vx.bar(i, v[j], color=q, width=.7, alpha=.8)
    lo, hi = l[s:].min(), h[s:].max(); pad = (hi-lo)*.05
    ax.plot(X, ma[20][s:], color=YE, lw=3.5, zorder=4, label=f"20일선 {ma[20][-1]:,.1f}")
    ax.plot(X, ma[60][s:], color=GR, lw=1.6, zorder=4, label=f"60일선 {ma[60][-1]:,.1f}")
    ax.plot(X, ma[200][s:], color="#c8b6ff", lw=1.6, zorder=4, label=f"200일선 {ma[200][-1]:,.1f}")
    if key in STOP_LINE:
        ax.axhline(STOP_LINE[key], color=PK, ls="--", lw=2.2, zorder=5)
        ax.text(1, STOP_LINE[key]-pad*.25, f"STOP선 {STOP_LINE[key]:,.2f}", color=PK, fontsize=14, weight="bold", va="top")
    ax.set_ylim(lo-pad, hi+pad)
    for z in (ax, vx):
        z.set_xlim(-1, N+1); z.grid(color=LN, lw=.6); z.tick_params(colors=MU, labelsize=12); [w.set_color(LN) for w in z.spines.values()]
        z.set_xticks(range(0, N, 15))
    ax.set_xticklabels([]); vx.set_xticklabels([d[s+i][2:].replace("-", ".") for i in range(0, N, 15)]); vx.set_yticks([])
    vx.text(.5, v[s:].max()*.95, "거래량", color=MU, fontsize=12, va="top")
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda y, _: f"{y:,.0f}"))
    lg = ax.legend(loc="upper right", facecolor=PN, edgecolor=LN, fontsize=14); [t.set_color(FG) for t in lg.get_texts()]
    # 오른쪽 판
    R = .69
    def card(y, hgt, no, title, q=FG):
        fig.add_artist(Rectangle((R-.012, y), .305, hgt, transform=fig.transFigure, facecolor=PN, edgecolor=LN))
        T(R, y+hgt-.036, f"{no}  {title}", q, 17, "bold")
    gq = {"STOP": PK, "LIMITED": YE, "ALLOW": GR}.get(lv, MU); pct = {"STOP": "0%", "LIMITED": "50%", "ALLOW": "100%"}.get(lv, "확인 필요")
    card(.705, .235, 1, "오늘 얼마나 실을까")
    T(R, .845, lv, gq, 32, "bold"); T(R+.12, .85, f"기준 한도의 {pct}", FG, 18, "bold"); T(R, .815, f"{gd} 판정 기준 · 코스피 중심 공통 게이트", MU, 13)
    if key in STOP_LINE:
        gap = last-STOP_LINE[key]
        T(R, .775, m(f"STOP선까지 {gap:,.0f}p ({gap/last*100:.1f}%)"), FG, 17, "bold"); T(R, .735, m(f"= 하루 평균 변동폭의 {gap/atr:.1f}배 — ") + ("하루에 닿을 수 있는 거리" if gap < atr else "하루 평균보다 먼 거리"), PK if gap < atr else MU, 15)
    else:
        T(R, .775, "이 지수에는 별도 STOP선이 없음", FG, 16); T(R, .735, "STOP은 코스피 종가·3월물·외국인으로 판정", MU, 14)
    card(.53, .155, 2, "하루에 얼마나 흔들리나")
    T(R, .595, f"약 {atr:,.0f}p  ({atr/last*100:.1f}%)", FG, 22, "bold"); T(R, .555, "최근 14일, 하루 고가~저가 폭의 평균(갭 포함)", MU, 14)
    a20, a60 = last > ma[20][-1], last > ma[60][-1]
    lab = {(1, 1): "둘다위", (1, 0): "20위60아래", (0, 1): "20아래60위", (0, 0): "둘다아래"}[(int(a20), int(a60))]
    txt = {"둘다위": "20·60일선 둘 다 위", "20위60아래": "20일선 위 · 60일선 아래", "20아래60위": "20일선 아래 · 60일선 위", "둘다아래": "20·60일선 둘 다 아래"}[lab]
    q = {"둘다위": GR, "둘다아래": PK}.get(lab, YE); r = combo[f"combo_{key}_뒤1년"]
    card(.245, .265, 3, "지금은 급락이 잦은 상태인가")
    T(R, .43, txt, q, 20, "bold"); T(R, .397, m(f"20일선 대비 {(last/ma[20][-1]-1)*100:+.1f}%   60일선 대비 {(last/ma[60][-1]-1)*100:+.1f}%"), FG, 14)
    T(R, .365, "다음 날 −3% 이하였던 비율 (25.12.30~26.12.30)", MU, 13)
    for i, (k, nm) in enumerate((("둘다위", "둘 다 위"), ("20위60아래", "20일선만 위"), ("20아래60위", "60일선만 위"), ("둘다아래", "둘 다 아래"))):
        x, y = R+(i % 2)*.145, .33-(i//2)*.04; now = k == lab
        T(x, y, f"{nm} {r[k][0]*100:.0f}%" + ("*" if r[k][1] < 30 else "") + (" ◀ 지금" if now else ""), q if now else FG, 15, "bold" if now else "normal")
    T(R, .257, "과거 빈도이며 확률 예측이 아님  (* 30일 미만, 자료 부족)", MU, 12)
    card(.07, .155, 4, "참고 가격 (반등 근거 아님)", MU)
    T(R, .145, f"최근 20일 고가 {h[-20:].max():,.2f}   저가 {l[-20:].min():,.2f}", FG, 15); k1 = h[-250:].max()
    T(R, .108, m(f"1년 고가 {k1:,.2f} 대비 {(last/k1-1)*100:.1f}%"), FG, 15)
    T(.045, .02, "푸른 배경 = 20일선 아래였던 날. 자료: KRX 정규장 일봉. 자동 지지·저항선은 검증에서 무작위선보다 낫지 않아 넣지 않음. 투자 판단 보조 자료.", MU, 12)
    out = f"assets/charts/{d[-1]}"; os.makedirs(out, exist_ok=True); p = f"{out}/auto_{key.lower()}.png"
    fig.savefig(p, dpi=100, facecolor=BG); plt.close(fig)
    print(p, "atr", round(atr, 2), round(atr/last*100, 2), lab, r[lab])


if __name__ == "__main__":
    combo = json.load(open("data/index_history/ma60_validation.json", encoding="utf-8")); lv, gd = gate()
    for k in KR: draw(k, combo, lv, gd)
