"""
보유 종목 20일선 계산 (GitHub Actions, 비공개 결과물)

- 종목 코드는 GitHub Secrets 의 HOLDINGS_CODES(쉼표로 구분)에서만 읽는다.
- 결과는 저장소에 커밋하지 않고 out/holdings_ma.csv 로 만들어
  워크플로가 1일 보관 실행 결과물(artifact)로만 올린다.
- 공개 저장소의 실행 기록(로그)에는 종목 코드·가격을 출력하지 않고 건수만 남긴다.

출력 열
  code, last_date, close, ma5, ma20, ma60, base_date, base_close, source, c_YYYYMMDD... (최근 25거래일 종가)

일봉 출처: FinanceDataReader(네이버) → pykrx 순서로 시도.
"""

import csv
import os
import sys
import time
from datetime import datetime, timedelta, timezone

import pandas as pd

KST = timezone(timedelta(hours=9))
KEEP_DAYS = 25
PAUSE = 0.2


def daily_fdr(code, start, end):
    import FinanceDataReader as fdr
    df = fdr.DataReader(code, start, end)
    if df is None or df.empty:
        raise RuntimeError("empty")
    return df["Close"]


def daily_pykrx(code, start, end):
    from pykrx import stock
    df = stock.get_market_ohlcv(start.replace("-", ""), end.replace("-", ""), code)
    if df is None or df.empty:
        raise RuntimeError("empty")
    return df["종가"]


def load(code, start, end):
    last = None
    for fn, label in ((daily_fdr, "FDR"), (daily_pykrx, "pykrx")):
        for attempt in range(2):
            try:
                s = pd.to_numeric(fn(code, start, end), errors="coerce").dropna()
                s = s[s > 0]
                s.index = pd.to_datetime(s.index)
                if len(s) < 20:
                    raise RuntimeError(f"short({len(s)})")
                return s, label
            except Exception as e:
                last = f"{label}:{type(e).__name__}"
                time.sleep(1.0)
    raise RuntimeError(last)


def main():
    raw = os.environ.get("HOLDINGS_CODES", "")
    codes = [c.strip().upper() for c in raw.replace("\n", ",").split(",") if c.strip()]
    if not codes:
        print("::error::HOLDINGS_CODES 비밀값이 비어 있습니다 (Settings → Secrets → Actions)")
        sys.exit(1)

    base = os.environ.get("BASE_DATE", "").strip().replace("-", "")
    end = datetime.now(KST).date()
    start = end - timedelta(days=150)
    s_start, s_end = start.isoformat(), end.isoformat()

    os.makedirs("out", exist_ok=True)
    rows, fails, sources, last_dates = [], 0, {}, {}
    for code in codes:
        try:
            s, label = load(code, s_start, s_end)
        except Exception:
            fails += 1
            rows.append({"code": code, "source": "FAIL"})
            continue
        sources[label] = sources.get(label, 0) + 1
        ld = s.index[-1].strftime("%Y%m%d")
        last_dates[ld] = last_dates.get(ld, 0) + 1
        r = {
            "code": code,
            "last_date": ld,
            "close": int(s.iloc[-1]),
            "ma5": round(float(s.tail(5).mean()), 2),
            "ma20": round(float(s.tail(20).mean()), 2),
            "ma60": round(float(s.tail(60).mean()), 2) if len(s) >= 60 else "",
            "base_date": base,
            "base_close": "",
            "source": label,
        }
        if base:
            hit = s[s.index.strftime("%Y%m%d") == base]
            if len(hit):
                r["base_close"] = int(hit.iloc[-1])
        for d, v in s.tail(KEEP_DAYS).items():
            r["c_" + d.strftime("%Y%m%d")] = int(v)
        rows.append(r)
        time.sleep(PAUSE)

    cols = ["code", "last_date", "close", "ma5", "ma20", "ma60", "base_date", "base_close", "source"]
    extra = sorted({k for r in rows for k in r if k.startswith("c_")})
    with open("out/holdings_ma.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=cols + extra)
        w.writeheader()
        for r in rows:
            w.writerow(r)

    # 로그에는 건수만 (종목 코드·가격은 출력하지 않음)
    print(f"::notice title=보유 종목 20일선::대상 {len(codes)}개, 성공 {len(codes) - fails}개, 실패 {fails}개, "
          f"출처 {sources}, 마지막 일봉 날짜별 건수 {last_dates}")


if __name__ == "__main__":
    main()
