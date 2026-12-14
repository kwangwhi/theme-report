"""임시 점검: 네이버 금융 페이지들이 GitHub Actions 에서 열리는지, 표 구조가 어떤지 출력만 한다 (저장 없음)."""
import io, sys, requests, pandas as pd
H={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36","Referer":"https://finance.naver.com/"}
D=sys.argv[1] if len(sys.argv)>1 else ""
U=[
 ("idx_kospi","https://finance.naver.com/sise/sise_index.naver?code=KOSPI"),
 ("idx_fut","https://finance.naver.com/sise/sise_index.naver?code=FUT"),
 ("inv_kospi",f"https://finance.naver.com/sise/investorDealTrendDay.naver?bizdate={D}&sosok=01"),
 ("inv_fut",f"https://finance.naver.com/sise/investorDealTrendDay.naver?bizdate={D}&sosok=03"),
 ("prog_kospi",f"https://finance.naver.com/sise/programDealTrendDay.naver?bizdate={D}&sosok=01"),
 ("deal_for_buy","https://finance.naver.com/sise/sise_deal_rank_iframe.naver?sosok=01&investor_gubun=9000&type=buy"),
 ("deal_ins_sell","https://finance.naver.com/sise/sise_deal_rank_iframe.naver?sosok=01&investor_gubun=1000&type=sell"),
 ("upper","https://finance.naver.com/sise/sise_upper.naver"),
 ("upjong","https://finance.naver.com/sise/sise_group.naver?type=upjong"),
 ("theme","https://finance.naver.com/sise/theme.naver"),
 ("upjong_detail","https://finance.naver.com/sise/sise_group_detail.naver?type=upjong&no=278"),
 ("mstock_up","https://m.stock.naver.com/api/stocks/up/KOSPI?page=1&pageSize=5"),
 ("mstock_value","https://m.stock.naver.com/api/stocks/marketValue/KOSPI?page=1&pageSize=5"),
 ("mstock_index","https://m.stock.naver.com/api/index/KOSPI/basic"),
 ("adrinfo","http://adrinfo.kr/"),
]
for name,u in U:
  print("\n=====",name,u)
  try:
    r=requests.get(u,headers=H,timeout=20); print("status",r.status_code,len(r.content), r.headers.get("content-type"))
    if "json" in (r.headers.get("content-type") or ""):
      print(r.text[:700]); continue
    t=r.content.decode("euc-kr",errors="replace") if "naver" in u else r.text
    try:
      ts=pd.read_html(io.StringIO(t))
      print("tables",len(ts))
      for i,df in enumerate(ts[:4]):
        df=df.dropna(how="all")
        print(f"-- table {i} shape {df.shape}"); print(df.head(6).to_string()[:900])
    except Exception as e:
      print("read_html fail",e); print(t[:600])
    if name in("idx_kospi","idx_fut","adrinfo"):
      import re; s=re.sub(r"<[^>]+>"," ",t); s=re.sub(r"\s+"," ",s); i=s.find("상한") if name=="idx_kospi" else 0; print("TEXT:",s[max(0,i-1500):i+600] if name!="adrinfo" else s[:1500])
  except Exception as e:
    print("ERR",type(e).__name__,e)
