"""
테마게이지 수집 (평일 15:42·16:12 KST 장마감 직후 + 20:40 통합 갱신, GitHub Actions) — 새 파일, 기존 수집 스크립트는 건드리지 않음

1) data/themes/theme_map.json 의 종목마다 최근 일봉(약 90거래일)을 받는다.
2) 종목별 오늘 등락률·추정 거래대금(종가×거래량)을 계산한다.
3) 중분류·대분류마다
   - 등락   = 소속 종목 등락률의 거래대금 가중 평균
   - 동반   = 상승 종목 수 / 전체 종목 수
   - 강도   = 테마 등락 − 시장 등락(코스피·코스닥 평균)
   - 거래대금 = 소속 종목 추정 거래대금 합(억원)
   - 60일 선 = 날마다 거래대금 가중 평균 수익률을 누적한 지수(시작=100)
4) data/themes/YYYY-MM-DD.json 과 data/themes/latest.json 저장.

가격 기준: 20:40 실행 시점의 일봉(네이버 경유) = 통합(KRX+NXT) 시세. KRX 정규장 종가와 다를 수 있다.
거래대금은 실제 체결 대금이 아니라 '종가×거래량' 추정치.
"""

import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone

import pandas as pd

KST = timezone(timedelta(hours=9))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAP_PATH = os.path.join(ROOT, "data", "themes", "theme_map.json")
OUT_DIR = os.path.join(ROOT, "data", "themes")
SPARK_DAYS = 60
PAUSE = 0.15
LIMIT_UP = 29.5

errors = []


def warn(where, msg):
    errors.append({"where": where, "error": str(msg)[:300]})
    print(f"::warning title={where}::{str(msg)[:300]}")


def daily(code, start, end):
    """네이버 → FDR 기본 → pykrx 순서로 일봉을 받는다."""
    import FinanceDataReader as fdr
    last = None
    for label, fn in (
        ("NAVER", lambda: fdr.DataReader(f"NAVER:{code}", start, end)),
        ("FDR", lambda: fdr.DataReader(code, start, end)),
        ("pykrx", lambda: _pykrx(code, start, end)),
    ):
        try:
            df = fn()
            if df is None or df.empty:
                raise RuntimeError("빈 일봉")
            df = df[["Close", "Volume"]].apply(pd.to_numeric, errors="coerce").dropna(subset=["Close"])
            df = df[df["Close"] > 0]
            df.index = pd.to_datetime(df.index)
            return df, label
        except Exception as e:
            last = f"{label}: {type(e).__name__}: {str(e)[:120]}"
    raise RuntimeError(last)


def _pykrx(code, start, end):
    from pykrx import stock
    df = stock.get_market_ohlcv(start.replace("-", ""), end.replace("-", ""), code)
    return df.rename(columns={"종가": "Close", "거래량": "Volume"})


def market_change(d_str):
    """코스피·코스닥 오늘 등락률(%)."""
    import FinanceDataReader as fdr
    out = {}
    start = (datetime.strptime(d_str, "%Y-%m-%d") - timedelta(days=15)).strftime("%Y-%m-%d")
    for name, sym in (("코스피", "NAVER:KOSPI"), ("코스닥", "NAVER:KOSDAQ")):
        try:
            df = fdr.DataReader(sym, start, d_str)
            df.index = pd.to_datetime(df.index)
            if df.index[-1].strftime("%Y-%m-%d") != d_str:
                raise RuntimeError(f"마지막 날짜 {df.index[-1].date()}")
            c = df["Close"].astype(float)
            out[name] = round((c.iloc[-1] / c.iloc[-2] - 1) * 100, 2)
        except Exception as e:
            warn(f"지수 {name}", e)
    return out


def names_check():
    """KRX Open API 가 있으면 코드→이름 사전(이름 확인용). 실패하면 빈 사전."""
    try:
        sys.path.insert(0, os.path.join(ROOT, "scripts"))
        from collect_signals import names_from_krx_openapi  # 읽기만 함
        return names_from_krx_openapi()
    except Exception as e:
        warn("종목명 확인(KRX Open API)", e)
        return {}


def wavg(rates, weights):
    tw = sum(weights)
    if tw <= 0:
        return sum(rates) / len(rates) if rates else None
    return sum(r * w for r, w in zip(rates, weights)) / tw


def group_stats(stocks, hist, mkt):
    """stocks: 오늘 값이 있는 종목 dict 목록, hist: code→DataFrame."""
    live = [s for s in stocks if s.get("rate") is not None]
    if not live:
        return None
    rate = wavg([s["rate"] for s in live], [s["value"] or 0 for s in live])
    up = sum(1 for s in live if s["rate"] > 0)
    value = sum(s["value"] or 0 for s in live)
    # 60일 선: 날짜별 거래대금 가중 평균 수익률 누적
    frames = []
    for s in live:
        df = hist.get(s["code"])
        if df is None or len(df) < 3:
            continue
        r = df["Close"].pct_change()
        w = (df["Close"] * df["Volume"]).shift(0)
        frames.append(pd.DataFrame({"r": r, "w": w}))
    spark = []
    if frames:
        idx = sorted(set().union(*[f.index for f in frames]))[-(SPARK_DAYS + 1):]
        level = 100.0
        for i, day in enumerate(idx):
            if i == 0:
                spark.append(100.0)
                continue
            rs, ws = [], []
            for f in frames:
                if day in f.index:
                    rv, wv = f.at[day, "r"], f.at[day, "w"]
                    if pd.notna(rv):
                        rs.append(float(rv))
                        ws.append(float(wv) if pd.notna(wv) else 0.0)
            if rs:
                level *= 1 + wavg(rs, ws)
            spark.append(round(level, 2))
    base = sum(mkt.values()) / len(mkt) if mkt else None
    leader = sorted(live, key=lambda s: (s["rate"] > 0, s["value"] or 0), reverse=True)[0]
    return {
        "rate": round(rate, 2),
        "up": up,
        "total": len(live),
        "strength": round(rate - base, 2) if base is not None else None,
        "value_eok": round(value / 1e8),
        "limit_up": sum(1 for s in live if s["rate"] >= LIMIT_UP),
        "leader": {"name": leader["name"], "rate": leader["rate"]},
        "spark": spark,
    }


def main():
    now = datetime.now(KST)
    d_str = os.environ.get("GAUGE_DATE", "").strip() or now.strftime("%Y-%m-%d")
    if len(d_str) == 8:
        d_str = f"{d_str[:4]}-{d_str[4:6]}-{d_str[6:]}"
    start = (datetime.strptime(d_str, "%Y-%m-%d") - timedelta(days=130)).strftime("%Y-%m-%d")

    tmap = json.load(open(MAP_PATH, encoding="utf-8"))
    krx_names = names_check()

    codes = {}
    for cat in tmap["categories"]:
        for th in cat["themes"]:
            for code, name in th["stocks"]:
                codes[code] = name

    hist, today, srcs = {}, {}, {}
    for code, name in codes.items():
        try:
            df, src = daily(code, start, d_str)
            df = df[df.index <= pd.Timestamp(d_str)]
            if df.index[-1].strftime("%Y-%m-%d") != d_str:
                raise RuntimeError(f"오늘 일봉 없음(마지막 {df.index[-1].date()})")
            hist[code] = df.tail(SPARK_DAYS + 5)
            c, p, v = float(df["Close"].iloc[-1]), float(df["Close"].iloc[-2]), float(df["Volume"].iloc[-1])
            today[code] = {"close": int(c), "rate": round((c / p - 1) * 100, 2), "value": c * v}
            srcs[src] = srcs.get(src, 0) + 1
        except Exception as e:
            warn(f"{name}({code})", e)
        if krx_names and code in krx_names and krx_names[code][0].replace(" ", "") != name.replace(" ", ""):
            warn(f"종목명 확인 {code}", f"분류표 '{name}' vs KRX '{krx_names[code][0]}'")
        time.sleep(PAUSE)

    if len(today) < len(codes) * 0.5:
        print(f"오늘 일봉이 있는 종목이 {len(today)}/{len(codes)} — 휴장일이거나 수집 실패. 파일을 만들지 않음.")
        for e in errors[:20]:
            print(e)
        sys.exit(0)

    mkt = market_change(d_str)

    out_cats = []
    for cat in tmap["categories"]:
        cat_stocks, out_themes = [], []
        for th in cat["themes"]:
            sl = []
            for code, name in th["stocks"]:
                t = today.get(code)
                sl.append({"code": code, "name": name,
                           "close": t["close"] if t else None,
                           "rate": t["rate"] if t else None,
                           "value": t["value"] if t else None})
            st = group_stats(sl, hist, mkt)
            if st is None:
                continue
            for s in sl:
                s["value_eok"] = round(s["value"] / 1e8) if s.get("value") else None
            out_themes.append({"name": th["name"], **st,
                               "stocks": sorted([{k: s[k] for k in ("code", "name", "close", "rate", "value_eok")} for s in sl],
                                                key=lambda s: (s["rate"] is not None, s["rate"] or 0), reverse=True)})
            cat_stocks += [s for s in sl if s["code"] not in {x["code"] for x in cat_stocks}]
        cst = group_stats(cat_stocks, hist, mkt)
        if cst is None:
            continue
        out_themes.sort(key=lambda t: t["rate"], reverse=True)
        out_cats.append({"name": cat["name"], **cst, "themes": out_themes})
    out_cats.sort(key=lambda c: c["rate"], reverse=True)

    gen = datetime.now(KST)
    result = {
        "date": d_str,
        "generated_at_kst": gen.strftime("%Y-%m-%d %H:%M"),
        "basis": (f"{gen.strftime('%H:%M')} 일봉(네이버 경유) = 통합(KRX+NXT) 시세 기준 — NXT 마감 뒤라 KRX 정규장 종가와 다를 수 있음. "
                  if gen.hour >= 20 else
                  f"{gen.strftime('%H:%M')} 일봉(네이버 경유) = 장마감 직후 값 — 대체로 KRX 정규장 종가이나 15:40 이후 NXT 애프터마켓 가격이 섞일 수 있음. 20:40에 통합 값으로 다시 갱신. ")
                 + "거래대금은 종가×거래량 추정치(억원).",
        "method": {"rate": "소속 종목 등락률의 거래대금 가중 평균", "up": "상승 종목 수/전체",
                   "strength": "테마 등락 − 시장 등락(코스피·코스닥 평균)", "spark": "60거래일 거래대금 가중 누적 지수(시작 100)"},
        "market": mkt,
        "sources": srcs,
        "coverage": {"ok": len(today), "total": len(codes)},
        "categories": out_cats,
        "errors": errors,
    }
    os.makedirs(OUT_DIR, exist_ok=True)
    for path in (os.path.join(OUT_DIR, f"{d_str}.json"), os.path.join(OUT_DIR, "latest.json")):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=1)
    print(f"저장: {d_str} · 종목 {len(today)}/{len(codes)} · 대분류 {len(out_cats)} · 오류 {len(errors)}")


if __name__ == "__main__":
    main()
