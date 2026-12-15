"""Standalone compact HTML renderer; no network or trading actions."""
import argparse
import html
import json
from pathlib import Path

def e(value):
    return html.escape(str(value if value is not None else "확인 필요"))

def table(headers, rows):
    return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+e(h)+'</th>' for h in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+e(v)+'</td>' for v in row)+'</tr>' for row in rows)+'</tbody></table></div>'

def render(money, review=None):
    review=review or {}
    all_themes=[r for r in money.get("themes",[]) if r.get("level")=="theme"]
    ranked=sorted((r for r in all_themes if r.get("value") is not None),key=lambda r:r["value"],reverse=True)
    def money_row(r):
        def pct(x):
            return f"{x:+.2f}%" if x is not None else None
        return [r["name"],f'{r["value"]/1e8:,.1f}' if r.get("value") is not None else None,pct(r.get("value_change_pct")),f'{r["up"]}/{r["total"]}',pct(r.get("weighted_rate")),pct(r.get("return_5"))]
    headers=["테마","거래대금(억)","전일 대비","상승/전체","가중 등락","5일 수익률"]
    indices=review.get("indices",{})
    cards=''.join('<div class="index"><b>'+e(k)+'</b><p>'+e(indices.get(k,{}).get("close"))+'</p><small>'+e(indices.get(k,{}).get("change"))+' · '+e(indices.get(k,{}).get("trend"))+'</small></div>' for k in ("KOSPI","KOSPI200","KOSDAQ"))
    summary=review.get("summary",[])[:3]
    summary=(summary+[None]*3)[:3]
    body='<h1>장마감 · '+e(money.get("date"))+'</h1><p class="muted">'+e(money.get("generated_at_kst"))+' · '+e(money.get("basis"))+'</p><div class="cards">'+cards+'</div>'
    body+='<section><h2>오늘 핵심 3줄</h2>'+''.join('<p>'+e(k)+' · '+e(v)+'</p>' for k,v in zip(("시장","수급","테마"),summary))+'</section>'
    body+='<section><h2>거래대금 상위 테마 (최대 3개)</h2><p class="muted">완전 수집된 테마만 표시. 거래대금 순위이며 주도 테마 확정 또는 순유입 순위가 아닙니다.</p>'+table(headers,[money_row(r) for r in ranked[:3]])+'</section>'
    body+='<section><h2>전일 판단 복기</h2><p>'+e(review.get("review"))+'</p><h2>다음 거래일 준비</h2>'+table(["항목","조건"],[[k,review.get("next",{}).get(k)] for k in ("시장 대응","단타 후보","스윙 후보","핵심 가격","진입 조건","손절·무효화","매매 금지")])+'</section>'
    sections=["시장·지수 분석","수급 심층 분석","테마 게이지","주도주 분석","특징주·뉴스","애프터마켓","복기 기록","참고 자료"]
    for name in sections:
        detail=table(headers,[money_row(r) for r in ranked]+[money_row(r) for r in all_themes if r.get("value") is None]) if name=="테마 게이지" else '<p>'+e(review.get("details",{}).get(name))+'</p>'
        if name=="참고 자료":
            detail+='<p>'+e(money.get("source"))+' · '+e(money.get("membership"))+' · '+e(money.get("map_sha256"))+'</p>'
        body+='<details><summary>'+e(name)+'</summary>'+detail+'</details>'
    return '<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>장마감 복기</title><style>body{font:15px/1.6 system-ui,sans-serif;background:#f5f6f8;color:#202632;margin:0}main{max-width:980px;margin:auto;padding:16px}h1{font-size:24px}h2{font-size:17px;margin:0 0 8px}section,details,.index{background:white;border:1px solid #dde1e6;border-radius:9px;padding:14px;margin:10px 0}.cards{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}.index{overflow-wrap:anywhere}.index p{font-size:20px;margin:4px 0}.muted,small{color:#606975;font-size:12px}.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}td,th{border-bottom:1px solid #e3e6ea;text-align:left;padding:7px;white-space:nowrap}summary{cursor:pointer;font-weight:600}p{margin:5px 0}@media(max-width:480px){main{padding:9px}.index{padding:7px}.index p{font-size:16px}}</style></head><body><main>'+body+'</main></body></html>'

def main():
    p=argparse.ArgumentParser()
    p.add_argument("money",type=Path)
    p.add_argument("--review",type=Path)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    money=json.loads(a.money.read_text(encoding="utf-8"))
    review=json.loads(a.review.read_text(encoding="utf-8")) if a.review else None
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(render(money,review),encoding="utf-8")

if __name__=="__main__":
    main()
