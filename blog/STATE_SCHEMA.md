# blog/state/YYYY-MM-DD.json 항목 (gen_close.py가 읽는 것)

없는 항목은 만들지 말고 비워 둔다 → 리포트에 '미수신'으로 나온다. 숫자는 문자열이 아니라 숫자로. 문장에는 <b>만 쓸 수 있다.

| 키 | 내용 |
|---|---|
| hts_final | [0200] 통합 20시 이후 최종. image, kospi/kosdaq/futures{개인,외국인,기관계,금융투자,투신,연기금등}(억원), program_million{차익,비차익}(백만원), futures_market{F: 3월물 종가}. **사용자 캡처로만 채운다. 잠정치·기사 값을 넣지 않는다** |
| infostock | kospi/kosdaq{개인,외국인,기관}(억원), futures_contracts{개인,외국인,기관}(계약), url |
| heatmap_close / heatmap_combined / heatmap_separate | MARKETRY 정규장 / 20:00 합산 / 20:00 별도. image, sectors{이름: 숫자}, stocks{이름: 숫자} |
| top_net_trades | 외국인/기관계/연기금/사모 → {매수: [[종목, 억원]], 매도: [[종목, 억원]]} (사용자 파일) |
| report.summary3 | 3줄 요약 |
| report.risk | 가장 큰 하방 위험 한두 문장 |
| report.themes_up / themes_down | 테마 문장 목록, 태그 [공시·실적] [테마] [발언·정치] 포함 |
| report.limit_up | [[종목, 등락, 태그, 사유]] |
| report.disclosures / cons / watch / schedule / memo | 문장 목록 |
| report.scenario | [[Bull/Base/Bear, 조건, 게이트·무효화]] |
| checkpoint_results | results{"①": ["○", "근거"]}, tally{"○": n, "△": n, "✕": n, "—": n} |
| hit_record_cumulative | total, hit, partial, miss, pending (합이 맞지 않으면 생성 중단) |
| checkpoints_for_next_day | date, items[①~⑨] |
| gate | `gen_close.py 날짜 gate`가 채운다 |
| blog_final | summary_url, full_url, built_by, built_at |

지수·이동평균은 data/index_history, ADR은 data/adr/history.json에서 자동으로 읽는다.
