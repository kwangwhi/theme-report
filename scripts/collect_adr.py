"""ADR 수집 (ADRINFO, 하루 1~2회) → data/adr/latest.json, data/adr/history.json
산식(사이트): 20거래일 상승종목 합 ÷ 하락종목 합 × 100. 못 읽으면 기존 파일을 그대로 두고 오류만 남긴다."""
import json
import os
import re
from datetime import datetime, timedelta, timezone

import requests

KST = timezone(timedelta(hours=9))


def main():
    os.makedirs("data/adr", exist_ok=True)
    now = datetime.now(KST).strftime("%Y-%m-%d %H:%M")
    out = {"generated_at_kst": now, "source": "http://www.adrinfo.kr/"}
    try:
        r = requests.get("http://www.adrinfo.kr/", timeout=20, headers={"User-Agent": "Mozilla/5.0"})
        r.raise_for_status(); r.encoding = r.apparent_encoding or "utf-8"
        t = re.sub(r"<(script|style).*?</\1>", " ", r.text, flags=re.S)
        t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t))
        for name in ("KOSPI", "KOSDAQ"):
            m = re.search(rf"\b{name}\b\s*(\d{{4}}-\d\d-\d\d)\s*\(?(\d\d:\d\d)?\)?\s*([\d.]+)\s*%?", t)
            if not m:
                raise ValueError(f"{name} 값을 찾지 못함: {t[:300]}")
            v = float(m.group(3))
            if not 20 <= v <= 400:
                raise ValueError(f"{name} 값 이상: {v}")
            out[name] = {"date": m.group(1), "time": m.group(2), "adr": v}
    except Exception as e:
        out["error"] = f"{type(e).__name__}: {str(e)[:400]}"
    json.dump(out, open("data/adr/latest.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if "error" not in out:
        p = "data/adr/history.json"
        h = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}
        for n in ("KOSPI", "KOSDAQ"):
            h.setdefault(out[n]["date"], {})[n] = out[n]["adr"]
        json.dump(dict(sorted(h.items())), open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(out)


if __name__ == "__main__":
    main()
