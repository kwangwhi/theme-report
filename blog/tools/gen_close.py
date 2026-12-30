"""
장마감 리포트 공통 양식 — 숫자·문장을 이 파일에 적지 않는다. 모두 blog/state/날짜.json 에서 읽는다.
  python3 blog/tools/gen_close.py 2027-01-04 gate   → 게이트 계산 후 state 에 저장
  python3 blog/tools/gen_close.py 2027-01-04 sum    → blog/날짜.html   (요약판)
  python3 blog/tools/gen_close.py 2027-01-04 full   → signal/날짜.html (전체판)
없는 자료는 '미수신'으로 표시한다. state 항목 설명: blog/STATE_SCHEMA.md
"""
import base64, glob, html, io, json, os, re, sys
from PIL import Image

R = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
DATE, MODE = sys.argv[1], sys.argv[2]
FULL = MODE == "full"
SP = f"{R}/blog/state/{DATE}.json"
S = json.load(open(SP, encoding="utf-8"))
RULE = json.load(open(f"{R}/blog/gate_rules.json", encoding="utf-8"))
IDX = {k: json.load(open(f"{R}/data/index_history/{k}.json", encoding="utf-8"))["bars"] for k in ("KOSPI", "KOSPI200", "KOSDAQ")}
KN = {"KOSPI": "코스피", "KOSPI200": "코스피200", "KOSDAQ": "코스닥"}
MISS = []
UP, DN, GY = "#d0202a", "#1a55c4", "#667085"


def get(k, name=None):
    v = S.get(k)
    if not v and name: MISS.append(name)
    return v or None


def num(t):
    m = re.search(r"[-−+]?[\d,]+\.?\d*", str(t or ""))
    return float(m.group(0).replace("−", "-").replace(",", "")) if m else None


def bars(k):
    b = IDX[k]
    if DATE not in b: return None
    d = sorted(x for x in b if x <= DATE); return b[DATE], b[d[-2]][3], [b[x][3] for x in d]


H = S.get("hts_final") or {}
fut = num((H.get("futures_market") or {}).get("F"))


def gate_calc():
    prev = next((json.load(open(f, encoding="utf-8")).get("gate") for f in sorted(glob.glob(f"{R}/blog/state/2*.json"), reverse=True)
                 if os.path.basename(f)[:10] < DATE and isinstance(json.load(open(f, encoding="utf-8")).get("gate"), dict)), None)
    k = bars("KOSPI"); fs = (H.get("kospi") or {}).get("외국인"); c = []
    c.append(("코스피 종가", k and k[0][3], RULE["kospi_close_below"], None if not k else k[0][3] < RULE["kospi_close_below"]))
    c.append(("외국인 현물(억원)", fs, RULE["foreign_spot_at_or_below_억"], None if fs is None else fs <= RULE["foreign_spot_at_or_below_억"]))
    c.append((RULE["futures_name"] + " 종가", fut, RULE["futures_close_below"], None if fut is None else fut < RULE["futures_close_below"]))
    hit = [x[0] for x in c if x[3]]; un = [x[0] for x in c if x[3] is None]
    lv = "STOP" if hit else (prev or {}).get("level", "STOP")
    why = f"STOP 조건 해당: {', '.join(hit)}" if hit else f"STOP 조건 해당 없음 → 직전 판정({lv}) 유지"
    if un: why += f". 미판정: {', '.join(un)}(자료 미수신)"
    rv = None
    if k:
        m = sum(k[2][-RULE["release_review"]["ma_days"]:])/RULE["release_review"]["ma_days"]; up = k[0][3] > m; gap = (k[0][3]/m-1)*100
        w = f"코스피 {k[0][3]:,.2f} / 20일선 {m:,.2f} ({gap:+.1f}%)".replace("-", "−")
        if lv == "STOP":
            if hit: rv = {"state": "불가", "text": f"해제 검토 대상 아님 — STOP 조건 해당. {w}"}
            elif not up: rv = {"state": "미충족", "text": f"해제 검토 조건 미충족 — 20일선 아래. {w}"}
            elif un: rv = {"state": "대기", "text": f"20일선 위지만 [0200] 최종을 받아야 판단 가능. {w}"}
            else: rv = {"state": "충족", "text": f"LIMITED(50%) 검토 조건 충족 — 올릴지는 휘휘가 결정. {w}"}
        elif not up: rv = {"state": "재점검", "text": f"{lv}인데 코스피가 20일선 아래로 마감 — 비중 재점검. {w}"}
    return {"level": lv, "review": rv, "ratio": f"기준 한도의 {RULE['ratio'][lv]}", "note": why, "final": not un, "previous": (prev or {}).get("level"),
            "checks": [{"조건": a, "값": b, "기준": x, "해당": y} for a, b, x, y in c]}


if MODE == "gate":
    S["gate"] = gate_calc(); json.dump(S, open(SP, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(S["gate"], ensure_ascii=False)); sys.exit()

# ---------- 화면 조각 ----------
_s = open(f"{R}/blog/tools/gen_close_20261223.py", encoding="utf-8").read()
exec(re.search(r"btn='''.*?'''", _s, re.S).group(0))
esc = lambda t: re.sub(r"&lt;(/?b)&gt;", r"<\1>", html.escape(str(t), quote=False))   # <b>만 허용
col = lambda v, t: f'<b style="color:{UP}">{t}</b>' if v > 0 else f'<b style="color:{DN}">{t}</b>' if v < 0 else t
mi = lambda t: t.replace("-", "−")
n = lambda v: "미수신" if v is None else col(v, mi(f"{v:+,.0f}"))
pc = lambda v, d=1: "—" if v is None else col(v, mi(f"{v:+.{d}f}%")) if round(v, d) else "0.0%"
sec = lambda t: f'<h2 style="font-size:20px;border-left:5px solid #1f6feb;padding-left:10px;margin:28px 0 10px">{t}</h2>'
p = lambda t: f'<p style="line-height:1.75;margin:6px 0">{t}</p>'
ul = lambda it: '<ul style="line-height:1.75;padding-left:20px;margin:6px 0">' + "".join(f"<li>{esc(i)}</li>" for i in it) + "</ul>"
none = lambda t: f'<p style="color:{GY};margin:6px 0">미수신: {t}</p>'


def table(head, rows, cap=""):
    st = "border:1px solid #d0d5dd;padding:6px 8px;font-size:14px;text-align:left;vertical-align:top"
    return (f'<div style="font-size:12px;color:{GY};margin:4px 0 2px">{cap}</div><div style="overflow-x:auto"><table style="border-collapse:collapse;width:100%;margin:4px 0 14px"><tr>'
            + "".join(f'<th style="{st};background:#f2f4f7">{x}</th>' for x in head) + "</tr>"
            + "".join("<tr>" + "".join(f'<td style="{st}">{c}</td>' for c in r) + "</tr>" for r in rows) + "</table></div>")


def img(path, cap, w=1200):
    f = os.path.join(R, path or "")
    if not path or not os.path.isfile(f): return none(cap)
    im = Image.open(f).convert("RGB"); im = im.resize((w, int(im.height*w/im.width))) if im.width > w else im
    b = io.BytesIO(); im.save(b, "JPEG", quality=76)
    return f'<div><img src="data:image/jpeg;base64,{base64.b64encode(b.getvalue()).decode()}" alt="{cap}" style="max-width:100%;border:1px solid #d0d5dd;border-radius:4px"><div style="font-size:12px;color:{GY};margin-bottom:8px">{cap}</div></div>'


Q = S.get("report") or {}
G = S.get("gate") or gate_calc()
B = []; add = B.append

ix = {k: bars(k) for k in IDX}
if not all(ix.values()): MISS.append("지수 일봉(18:10 자동 수집)")
line = " · ".join(f"{KN[k]} {v[0][3]:,.2f}({mi(f'{(v[0][3]/v[1]-1)*100:+.2f}%')})" for k, v in ix.items() if v and k != "KOSPI200")
add(f'<h1 style="font-size:24px;margin:6px 0 4px">{esc(Q.get("title") or f"{DATE[2:].replace(chr(45), chr(46))} 장마감 — {line}")}</h1>')
add(f'<div style="font-size:12px;color:{GY}">지수·등락률은 KRX 정규장, 수급은 표마다 기준 표기 · 투자 판단 보조 자료이며 매매 권유가 아닙니다.</div>')
add(sec("3줄 요약")); add(ul(Q["summary3"]) if Q.get("summary3") else p(line or "지수 미수신"))
c = {"STOP": "#d92d20", "LIMITED": "#b54708", "ALLOW": "#067647"}.get(G["level"], GY)
add(sec("🎯 내일 얼마나 실을까"))
chk = "".join(f'<li>{x["조건"]}: ' + ("미수신" if x["값"] is None else mi(f'{x["값"]:,.2f}'.rstrip("0").rstrip("."))) + mi(f' (기준 {x["기준"]:,})') + " — " + {True: '<b style="color:#d92d20">해당</b>', False: "해당 없음", None: "미판정"}[x["해당"]] + "</li>" for x in G.get("checks", []))
add(f'<div style="border:2px solid {c};border-radius:8px;padding:12px 14px;line-height:1.75">매매 게이트 <b style="font-size:19px;color:{c}">{G["level"]} — {esc(G.get("ratio", ""))}</b>'
    + ("" if G.get("final", True) else ' <b>(잠정 — [0200] 20시 최종 대기)</b>') + (f'<br><b>가장 큰 하방 위험</b> — {esc(Q["risk"])}' if Q.get("risk") else "")
    + ((lambda v: f'<div style="margin:6px 0;padding:6px 10px;border-radius:6px;background:{"#ecfdf3" if v["state"] == "충족" else "#fff4d6" if v["state"] in ("대기", "재점검") else "#f2f4f7"}"><b>해제 검토:</b> {esc(v["text"])}</div>')(G["review"]) if G.get("review") else "")
    + f'{esc(G.get("note", ""))}' + (f'<ul style="margin:4px 0;padding-left:20px">{chk}</ul>' if chk else "") + "</div>")

add(sec("📊 지수"))
rows = []
for k, v in ix.items():
    if not v: rows.append([KN[k]] + ["미수신"]*6); continue
    (o, h, l, cl, _), pv, cs = v; m20, m60 = sum(cs[-20:])/20, sum(cs[-60:])/60
    st = "둘 다 위" if cl > m20 and cl > m60 else "둘 다 아래" if cl <= m20 and cl <= m60 else "20일선만 위" if cl > m20 else "60일선만 위"
    rows.append([KN[k], f"{o:,.2f}", f"{h:,.2f}", f"{l:,.2f}", f"<b>{cl:,.2f}</b>", pc((cl/pv-1)*100, 2), f"{st} (20일 {m20:,.1f} · 60일 {m60:,.1f})"])
add(table(["지수", "시가", "고가", "저가", "종가", "등락", "이동평균"], rows, "KRX 정규장 확정 일봉. 이동평균은 계산값. 20일선 아래에서는 과거에 급락이 더 잦았음(방향 예측 아님)."))
for k in (("kospi", "kosdaq", "kospi200") if FULL else ("kospi", "kosdaq")):
    add(img(f"assets/charts/{DATE}/auto_{k}.png", f"{KN[k.upper()]} 자동 차트"))

add(sec("💸 수급"))
if H.get("kospi"):
    def r3(k, nm):
        x = H.get(k) or {}; sub = " · ".join(f"{a} {mi(f'{x[b]:+,}')}" for a, b in (("금투", "금융투자"), ("투신", "투신"), ("연기금", "연기금등")) if x.get(b) is not None)
        return [nm, n(x.get("개인")), n(x.get("외국인")), n(x.get("기관계")) + (f' <span style="color:{GY}">({sub})</span>' if sub else "")]
    add(table(["억원", "개인", "외국인", "기관"], [r3("kospi", "코스피"), r3("kosdaq", "코스닥"), r3("futures", "선물")], "HTS [0200] 통합(KRX+NXT) 20시 이후 최종. 선물도 억원."))
    pm = H.get("program_million") or {}; b0 = None
    if fut and ix["KOSPI200"]: b0 = fut - ix["KOSPI200"][0][3]
    f4 = [("현물", (H["kospi"] or {}).get("외국인")), ("선물", (H.get("futures") or {}).get("외국인")), ("시장 베이시스", b0), ("비차익 프로그램", pm.get("비차익"))]
    ok = [x for x in f4 if x[1] is not None]
    add(p(f"<b>외국인 4조건: {sum(x[1] > 0 for x in ok)}/{len(ok)}</b> — " + " · ".join(f"{a} {'○' if v > 0 else '✕'}" + (mi(f'({v:+.2f})') if a == '시장 베이시스' else '') for a, v in ok) + " (비차익은 프로그램 전체)"))
else:
    MISS.append("[0200] 통합 수급 최종"); add(none("[0200] 시장종합 20시 이후 최종 — 캡처를 받으면 갱신"))
I = S.get("infostock") or {}
if I.get("kospi"):
    g3 = lambda k: [n((I.get(k) or {}).get(x)) for x in ("개인", "외국인", "기관")]
    if FULL or not H.get("kospi"):
        add(table(["", "개인", "외국인", "기관"], [["코스피(억원)"]+g3("kospi"), ["코스닥(억원)"]+g3("kosdaq"), ["선물(<b>계약</b>)"]+g3("futures_contracts")], "인포스탁 마감체크, KRX 정규장 15:30 기준. 선물은 계약 단위라 억원과 비교하지 않음."))
else: MISS.append("인포스탁 마감체크")

T = S.get("top_net_trades")
if T:
    ETF = ("KODEX", "TIGER", "ACE", "RISE", "PLUS", "SOL ", "KIWOOM", "HANARO", "WON ", "TIME ", "KoAct")
    def tops(ks, m):
        cs = [[x for x in (T.get(k) or {}).get(t, []) if not x[0].startswith(ETF)][:m] for k in ks for t in ("매수", "매도")]
        return table([f"{k} 순{t}" for k in ks for t in ("매수", "매도")], [[(f"{esc(q[i][0])} {n(q[i][1])}" if i < len(q) else "") for q in cs] for i in range(max(map(len, cs), default=0))], "억원, ETF 제외. 사용자 파일.")
    add(sec("🛒 외국인·기관이 산 종목 / 판 종목")); add(tops(("외국인", "기관계"), 15 if FULL else 7))
    if FULL and T.get("연기금"): add(tops(("연기금", "사모"), 10))
if Q.get("view"): add(f'<div style="background:#f2f4f7;border-radius:6px;padding:10px 14px;margin:8px 0;font-size:14px;line-height:1.7">{esc(Q["view"])}</div>')

add(sec("🏷️ 섹터 흐름 (MARKETRY)"))
hc, hm, hs = S.get("heatmap_close"), S.get("heatmap_combined"), S.get("heatmap_separate"); base = hc or hm
if base:
    f = lambda d, g, k: ((d or {}).get(g) or {}).get(k)
    if FULL or not hc: add(img(base.get("image"), "정규장 히트맵" if hc else "20:00 합산 히트맵"))
    if FULL and hs: add(img(hs.get("image"), "20:00 별도(정규장 종가 대비)"))
    hd = ["정규장 15:30", "20:00 합산", "마감 후 변화"]; se = sorted(base["sectors"], key=lambda k: -base["sectors"][k])
    se = se if FULL else se[:4]+se[-4:]
    add(table(["섹터"]+hd, [[k, pc(f(hc, "sectors", k)), pc(f(hm, "sectors", k)), pc(f(hs, "sectors", k))] for k in se], ("" if FULL else "상·하위 4개. ")+"마감 후 변화는 '별도' 화면 직접값."))
    if base.get("stocks"): add(table(["종목"]+hd, [[k, pc(f(hc, "stocks", k)), pc(f(hm, "stocks", k)), pc(f(hs, "stocks", k))] for k in list(base["stocks"])[:20 if FULL else 6]]))
else: MISS.append("MARKETRY 히트맵"); add(none("MARKETRY 히트맵"))

add(sec("🧭 테마·재료"))
if Q.get("themes_up") or Q.get("themes_down"): add(p("<b>상승</b>")+ul(Q.get("themes_up", []))+p("<b>하락</b>")+ul(Q.get("themes_down", [])))
else: MISS.append("테마"); add(none("테마"))
L = Q.get("limit_up")
if L: add(table(["상한가", "등락", "태그", "사유"], [[esc(x) for x in r] for r in L], "사유를 찾지 못하면 [사유 미확인].") if FULL else p("<b>상한가:</b> "+" · ".join(f"{esc(r[0])} {esc(r[2])}" for r in L)))
if Q.get("disclosures"): add(sec("📢 주요 공시")); add(ul(Q["disclosures"] if FULL else Q["disclosures"][:3]))
if Q.get("watch"): add(sec("🔎 관찰 종목")); add(ul(Q["watch"])); add(p("매수 신호가 아니라 관찰 목록입니다. 게이트가 우선합니다."))

add(sec("📈 ADR"))
ap = f"{R}/data/adr/history.json"; A = json.load(open(ap, encoding="utf-8")) if os.path.exists(ap) else {}
if DATE in A:
    ds = [x for x in sorted(A) if x <= DATE][-3:]
    add(table([""]+[x[5:].replace("-", "/") for x in ds], [[KN[k]]+[f"{A[x].get(k, 0):.2f}" for x in ds] for k in ("KOSPI", "KOSDAQ")], "ADRINFO. 최근 20거래일 상승 종목 합 ÷ 하락 종목 합 × 100. 120 이상 과열, 75 이하 바닥권."))
else: MISS.append("ADR"); add(none("ADR"))
if Q.get("cons"): add(sec("⚠️ 반대 근거")); add(ul(Q["cons"]))

C = S.get("checkpoint_results") or {}; K = S.get("hit_record_cumulative") or {}
if C.get("results"):
    t = C.get("tally", {}); s1 = " · ".join(f"{a}{b}" for a, b in t.items()); s2 = f"누적 {K['total']}건(○{K['hit']} · △{K['partial']} · ✕{K['miss']} · …{K['pending']})" if K else "누적 미기록"
    if K and K["hit"]+K["partial"]+K["miss"]+K["pending"] != K["total"]: sys.exit("오류: 누적 기록 합이 맞지 않음")
    add(sec("📝 지난 체크포인트 채점")); add(p(f"{s1} → {s2}"))
    if FULL: add(table(["", "판정", "근거"], [[k, v[0], esc(v[1])] for k, v in C["results"].items()]))
if FULL and Q.get("scenario"): add(sec("🔭 시나리오 (확률 표기 없음)")); add(table(["", "조건", "게이트 · 무효화"], [[esc(x) for x in r] for r in Q["scenario"]]))
N = (S.get("checkpoints_for_next_day") or {}).get("items")
add(sec("✅ 다음 거래일 체크포인트")); add(ul(N) if N else none("체크포인트"))
if Q.get("schedule"): add(sec("📅 일정")); add(ul(Q["schedule"] if FULL else Q["schedule"][:4]))
if FULL and H.get("image"): add(sec("📎 원본 캡처")); add(img(H["image"], "[0200] 시장종합(통합) 20시 이후"))
add(f'<p style="font-size:12px;color:{GY};margin-top:18px">출처: {esc(Q.get("sources") or "KRX 일봉 · 인포스탁 · MARKETRY · ADRINFO · HTS [0200]")} ※ 투자 판단 보조 자료이며 매매 권유가 아닙니다.</p>')

memo = (["<b>미수신:</b> " + ", ".join(dict.fromkeys(MISS))] if MISS else ["모든 필수 자료 수신"]) + Q.get("memo", [])
memo = f'<div style="background:#fff8c5;border:1px solid #e3c500;border-radius:6px;padding:10px 14px;font-size:13px;line-height:1.6;margin-bottom:12px"><b>작성 메모 (붙여넣기 제외)</b>{ul(memo)}</div>'
title = f"{DATE[2:].replace('-', '.')} 장마감 — " + ("기록용 전체판" if FULL else "블로그 요약판")
out = (f'<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title>'
       f'<meta name="claude:search" content="{DATE} 한국 주식시장 장마감. {line}. 매매 게이트 {G["level"]}."></head><body style="max-width:{1000 if FULL else 760}px;margin:0 auto;padding:12px;'
       f"font-family:-apple-system,'Malgun Gothic',sans-serif;color:#101828;background:#fff;word-break:keep-all;overflow-wrap:anywhere\">{memo}{'' if FULL else btn}<div id=\"post\">{''.join(B)}</div></body></html>")
if re.search(r"(?<![\d,])(1,000,000|20,000원|50,000원)", re.sub(r"base64,[^\"]+", "", out)): sys.exit("오류: 계좌 금액으로 보이는 문구가 있음")
path = f"{R}/{'signal' if FULL else 'blog'}/{DATE}.html" if len(sys.argv) < 4 else sys.argv[3]
open(path, "w", encoding="utf-8").write(out); print(path, len(out), "미수신:", ", ".join(dict.fromkeys(MISS)) or "없음")
