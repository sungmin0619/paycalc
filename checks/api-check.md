# 공공데이터 API 해외 서버 호출 시험

- 실행 시각: 2026-12-15 13:53 KST
- 실행 위치: GitHub Actions 서버(해외)
- 데이터: 국토교통부_아파트 매매 실거래가 자료
- 조건: 서울 종로구(11110), 2026년 10월

- HTTP 상태: 200
- resultCode: 000
- resultMsg: OK
- totalCount: 29
- 판정: 성공

## 받아온 거래 예시 (최대 3건)

| 단지 | 거래금액(만원) | 전용면적 | 계약일 |
|---|---|---|---|
| 롯데캐슬천지인 | 130,000 | 111.73 | 2026-10-2 |
| 블루빌 | 30,000 | 42.94 | 2026-10-31 |
| 일성빌라트 | 85,000 | 84.99 | 2026-10-16 |

## 가공 모듈 실데이터 검산

- 한 번에 받기: 전체 29건 중 29건 수신, 호출 1회
- 10건씩 나눠 받기: 전체 29건 중 29건 수신, 호출 3회, 두 방식 결과 일치: 예
- 원본 항목 이름(20개): aptDong, aptNm, buildYear, buyerGbn, cdealDay, cdealType, dealAmount, dealDay, dealMonth, dealYear, dealingGbn, estateAgentSggNm, excluUseAr, floor, jibun, landLeaseholdGbn, rgstDate, sggCd, slerGbn, umdNm
- 가공에서 쓰지 않는 원본 항목: 없음
- cdealType 값 분포: (빈값)=28, O=1
- dealingGbn 값 분포: 중개거래=26, 직거래=3
- slerGbn 값 분포: 개인=28, 기타=1
- buyerGbn 값 분포: 개인=29
- landLeaseholdGbn 값 분포: N=29
- cdealDay: 값 있는 것 1건, 예시 ['26.12.07'], 날짜로 못 읽은 것 0건 []
- rgstDate: 값 있는 것 5건, 예시 ['26.10.26', '26.10.30', '26.10.23'], 날짜로 못 읽은 것 0건 []
- 정리 후 빈값 건수: {'dealDate': 0, 'priceManwon': 0, 'areaM2': 0, 'pricePerPyeongManwon': 0, 'floor': 0, 'buildYear': 0}
- 해제 제외 28건, 해제 1건
- 월 요약: [{'type': 'monthlySummary', 'districtCode': '11110', 'dealMonth': '202610', 'deals': 28, 'medianPriceManwon': 86850.0, 'meanPriceManwon': 85666.8, 'minPriceManwon': 11000, 'maxPriceManwon': 260000, 'medianPricePerPyeongManwon': 4277.5, 'cancelledDeals': 1, 'source': '국토교통부 아파트 매매 실거래가 자료 (data.go.kr)'}]
- 원본에서 따로 계산한 값(건수 28, 중앙값 86850.0, 최저 11000, 최고 260000)과 일치: 예
- 단지·면적별 요약 24묶음

정리된 거래 예시 1건:

```
{'dealDate': '2026-10-02', 'dealMonth': '202610', 'districtCode': '11110', 'legalDong': '숭인동', 'lotNumber': '76', 'apartment': '롯데캐슬천지인', 'building': None, 'floor': 21, 'buildYear': 2004, 'priceManwon': 130000, 'priceKrw': 1300000000, 'areaM2': 111.73, 'areaPyeong': 33.8, 'pricePerM2Manwon': 1163.5, 'pricePerPyeongManwon': 3846.3, 'dealMethod': 'brokered', 'sellerType': 'individual', 'buyerType': 'individual', 'agentDistrict': '서울 종로구', 'isCancelled': False, 'cancelledOn': None, 'registeredOn': None, 'landLeasehold': False, 'source': '국토교통부 아파트 매매 실거래가 자료 (data.go.kr)'}
```
