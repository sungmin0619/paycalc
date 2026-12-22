# 급여 계산기

2027년 최저임금 기준 주휴수당·최저임금 월급 계산기. 정적 사이트(GitHub Pages).

- 기준 수치는 `assets/calc.js`의 `MIN_WAGE`에 있습니다. 고용노동부 고시가 바뀌면 여기와 각 페이지 하단 문구를 함께 고칩니다.
- 새 계산기는 폴더 하나에 `index.html`을 추가하고 `index.html` 목록과 `sitemap.xml`에 등록합니다.
- 공식 출처로 확인하지 못한 수치는 넣지 않습니다.
- 산식 검산: `node checks/calc_test.js`. 중개보수 요율은 `assets/calc.js`의 `BROKERAGE`에 있습니다(서울·경기 조례 별표 1).
- 전월세 전환 계산기(`jeonwolse/`)의 기준금리는 `assets/calc.js`의 `CONVERSION.baseRate`에 있습니다. 한국은행이 기준금리를 바꾸면 여기와 페이지 하단 문구를 함께 고칩니다.

## 공공데이터 도구

- `actors/apt-trade/`: 국토교통부 아파트 매매 실거래가(공공데이터포털 오픈API)를 받아 거래 목록과 월별·단지별 요약으로 정리하는 Apify 도구. 인증키는 이용자가 직접 넣으며 코드·로그·결과물에 남기지 않습니다.
- `scripts/api_check.py`: 호출 시험과 가공 모듈 실데이터 검산. 결과는 `checks/api-check.md`.
- `scripts/build_site_data.py`: 지역별 최근 실거래가를 단지·면적별 요약 파일(`data/apt/`)로 만드는 프로그램. 검산은 `python3 scripts/test_build_site_data.py`.
- 출처: 국토교통부, 공공데이터포털(data.go.kr). 이 저장소는 개인이 만든 것으로 공공기관과 무관합니다.
