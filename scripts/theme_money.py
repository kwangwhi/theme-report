"""Actual reported turnover supplement. Does not modify the existing gauge.
Scope: configured theme map; provider's KRX/NXT scope must be verified.
"""
import argparse
import csv
import hashlib
import json
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

def aggregate(members, rows):
    names = dict((str(code), name) for code, name in members)
    valid = [dict(rows[c], name=names[c]) for c in names
             if c in rows and rows[c]["value"] is not None and rows[c]["rate"] is not None]
    missing = sorted(set(names) - {r["code"] for r in valid})
    n = len(valid)
    value = sum(r["value"] for r in valid)
    up = sum(r["rate"] > 0 for r in valid)
    complete = n > 0 and not missing
    return dict(total=len(names), observed=n, missing=missing, up=up,
                down=sum(r["rate"] < 0 for r in valid),
                flat=sum(r["rate"] == 0 for r in valid),
                up_pct=100*up/n if n else None,
                rate=sum(r["rate"] for r in valid)/n if n else None,
                weighted_rate=sum(r["rate"]*r["value"] for r in valid)/value if value else None,
                value=value if complete else None, observed_value=value,
                leaders_money=sorted(valid,key=lambda r:r["value"],reverse=True)[:5],
                leaders_rate=sorted(valid,key=lambda r:r["rate"],reverse=True)[:5])

def build(mapping, rows):
    out=[]
    for cat in mapping["categories"]:
        members=[]
        for th in cat["themes"]:
            members.extend(th["stocks"])
            out.append(dict(category=cat["name"],name=th["name"],level="theme",**aggregate(th["stocks"],rows)))
        out.append(dict(category=cat["name"],name=cat["name"],level="category",**aggregate(members,rows)))
    return out

def load(day):
    from collect_signals import market_today_pykrx
    df, src = market_today_pykrx(day.replace("-",""))
    rows={}
    for r in df.itertuples(index=False):
        c=str(r.code)
        if c in rows:
            raise ValueError("Duplicate market code: "+c)
        v,p=float(r.value),float(r.rate)
        rows[c]=dict(code=c,market=r.market,value=int(v) if math.isfinite(v) and v>=0 and v.is_integer() else None,
                     rate=p if math.isfinite(p) else None)
    if not rows or not any(r["value"] for r in rows.values()):
        raise ValueError("No valid turnover")
    return rows,src

def metrics(current, previous):
    prev=previous[-1]["value"] if previous and previous[-1] else None
    val=current["value"]
    current["value_change_pct"]=(val/prev-1)*100 if prev and val is not None else None
    for n in (5,20):
        vals=[r["value"] if r else None for r in previous[-n:]]
        current[f"value_ratio_{n}"]=val/(sum(vals)/n) if val is not None and len(vals)==n and all(v is not None for v in vals) and sum(vals)>0 else None
    for n in (5,20,60):
        rates=[r["weighted_rate"] if r and r["value"] is not None else None for r in previous[-(n-1):]]
        rates.append(current["weighted_rate"] if val is not None else None)
        current[f"return_{n}"]=(math.prod(1+r/100 for r in rates)-1)*100 if len(rates)==n and all(r is not None for r in rates) else None

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--date",required=True)
    p.add_argument("--map",type=Path,default=ROOT/"data/themes/theme_map.json")
    p.add_argument("--out",type=Path,default=ROOT/"data/theme_money")
    p.add_argument("--history",type=int,default=1,choices=range(1,62),metavar="1..61")
    a=p.parse_args()
    date=datetime.strptime(a.date,"%Y-%m-%d").date()
    raw=a.map.read_bytes()
    mapping=json.loads(raw)
    from pykrx import stock
    sessions=stock.get_previous_business_days(fromdate=(date-timedelta(days=max(15,a.history*3))).strftime("%Y%m%d"),todate=date.strftime("%Y%m%d"))
    days=sorted(set(x.strftime("%Y-%m-%d") for x in sessions))
    if a.date not in days:
        raise ValueError("Date not a verified exchange session")
    a.out.mkdir(parents=True,exist_ok=True)
    history=[]
    for day in days[-a.history:]:
        rows,src=load(day)
        stats=build(mapping,rows)
        for s in stats:
            key=(s["level"],s["category"],s["name"])
            prior=[old.get(key) for old in history]
            metrics(s,prior)
        history.append({(s["level"],s["category"],s["name"]):s for s in stats})
        payload=dict(date=day,generated_at_kst=datetime.now(timezone(timedelta(hours=9))).isoformat(),
                     source=src,unit="KRW",basis="Provider daily reported turnover; KRX/NXT scope not independently verified",
                     membership="Configured current map applied retrospectively, not point-in-time",
                     map_sha256=hashlib.sha256(raw).hexdigest(),themes=stats)
        (a.out/f"{day}.json").write_text(json.dumps(payload,ensure_ascii=False,indent=2,allow_nan=False),encoding="utf-8")
    fields=["level","category","name","total","observed","up","down","flat","up_pct","rate","weighted_rate","value","observed_value","value_change_pct","value_ratio_5","value_ratio_20","return_5","return_20","return_60"]
    with (a.out/f"{a.date}.csv").open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore")
        w.writeheader()
        w.writerows(stats)

if __name__=="__main__":
    main()
