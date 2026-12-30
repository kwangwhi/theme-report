"""
지수 일봉 이력 수집 (코스피·코스닥·코스피200)

- 네이버 일봉을 받아 data/index_history/<지수>.json 에 저장한다. (정규장 기준)
- 매번 전체 기간을 새로 받아 덮어쓰므로, 마감 전 값이 섞였더라도 다음 실행에서 확정값으로 바뀐다.
- 야후 일봉과 날짜별 종가를 비교해 0.05% 넘게 다른 날을 check.json 에 남긴다.
- 숫자를 지어내지 않는다. 받기에 실패하면 기존 파일을 그대로 둔다.
"""
import json
import os
from datetime import datetime, timedelta, timezone

import FinanceDataReader as fdr

KST = timezone(timedelta(hours=9))
START = "2009-06-01"  # 2010~2025 장기 검증 + 이동평균 계산용 여유
OUT = "data/index_history"
TARGETS = {"KOSPI": ("NAVER:KOSPI", "YAHOO:^KS11"),
           "KOSDAQ": ("NAVER:KOSDAQ", "YAHOO:^KQ11"),
           "KOSPI200": ("NAVER:KPI200", "YAHOO:^KS200")}


def rows(symbol):
    df = fdr.DataReader(symbol, START)
    out = {}
    for d, r in df.iterrows():
        v = [r.get(c) for c in ("Open", "High", "Low", "Close", "Volume")]
        if any(x is None or x != x for x in v[:4]):
            continue
        out[d.strftime("%Y-%m-%d")] = [round(float(x), 2) for x in v[:4]] + [float(v[4] or 0)]
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    now = datetime.now(KST)
    today = now.strftime("%Y-%m-%d")
    check = {"generated_at_kst": now.strftime("%Y-%m-%d %H:%M"), "items": {}}
    for name, (main_sym, ref_sym) in TARGETS.items():
        info = {"source": main_sym, "reference": ref_sym}
        check["items"][name] = info
        try:
            a = rows(main_sym)
        except Exception as e:
            info["error"] = f"{type(e).__name__}: {str(e)[:200]}"
            continue
        if now.hour * 60 + now.minute < 15 * 60 + 45:
            a.pop(today, None)  # 장중 값은 저장하지 않는다
        info["bars"] = len(a)
        if len(a) < 300:
            info["error"] = "봉이 너무 적어 저장하지 않음"
            continue
        info["first"], info["last"] = min(a), max(a)
        info["bad_ohlc"] = [d for d, (o, h, l, c, _) in a.items() if not (l <= min(o, c) and h >= max(o, c))]
        try:
            b = rows(ref_sym)
            same = [d for d in a if d in b]
            info["compared_days"] = len(same)
            info["close_diff_over_0.05pct"] = [
                [d, a[d][3], b[d][3]] for d in same if abs(a[d][3] / b[d][3] - 1) > 0.0005]
            info["missing_vs_reference"] = [d for d in b if d not in a and d <= max(a)]
        except Exception as e:
            info["reference_error"] = f"{type(e).__name__}: {str(e)[:200]}"
        with open(f"{OUT}/{name}.json", "w", encoding="utf-8") as f:
            json.dump({"name": name, "basis": "KRX 정규장 일봉", "source": main_sym,
                       "columns": ["open", "high", "low", "close", "volume"],
                       "bars": a}, f, ensure_ascii=False, indent=0)
    with open(f"{OUT}/check.json", "w", encoding="utf-8") as f:
        json.dump(check, f, ensure_ascii=False, indent=1)
    print(json.dumps(check, ensure_ascii=False)[:3000])


if __name__ == "__main__":
    main()
