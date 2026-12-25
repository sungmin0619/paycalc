# 공공데이터 API 해외 서버 호출 시험

- 실행 시각: 2026-12-25 14:11 KST
- 실행 위치: GitHub Actions 서버(해외)
- 데이터: 국토교통부_아파트 매매 실거래가 자료
- 조건: 서울 종로구(11110), 2026년 10월

- HTTP 상태: 200
- resultCode: 000
- resultMsg: OK
- totalCount: 30
- 판정: 성공

## 받아온 거래 예시 (최대 3건)

| 단지 | 거래금액(만원) | 전용면적 | 계약일 |
|---|---|---|---|
| 롯데캐슬천지인 | 130,000 | 111.73 | 2026-10-2 |
| 블루빌 | 30,000 | 42.94 | 2026-10-31 |
| 일성빌라트 | 85,000 | 84.99 | 2026-10-16 |

## 가공 모듈 실데이터 검산

- 한 번에 받기: 전체 30건 중 30건 수신, 호출 1회
- 10건씩 나눠 받기: 전체 30건 중 30건 수신, 호출 3회, 두 방식 결과 일치: 예
- 원본 항목 이름(20개): aptDong, aptNm, buildYear, buyerGbn, cdealDay, cdealType, dealAmount, dealDay, dealMonth, dealYear, dealingGbn, estateAgentSggNm, excluUseAr, floor, jibun, landLeaseholdGbn, rgstDate, sggCd, slerGbn, umdNm
- 가공에서 쓰지 않는 원본 항목: 없음
- cdealType 값 분포: (빈값)=28, O=2
- dealingGbn 값 분포: 중개거래=27, 직거래=3
- slerGbn 값 분포: 개인=29, 기타=1
- buyerGbn 값 분포: 개인=30
- landLeaseholdGbn 값 분포: N=30
- cdealDay: 값 있는 것 2건, 예시 ['26.11.20', '26.12.07'], 날짜로 못 읽은 것 0건 []
- rgstDate: 값 있는 것 11건, 예시 ['26.12.03', '26.12.07', '26.12.15'], 날짜로 못 읽은 것 0건 []
- 정리 후 빈값 건수: {'dealDate': 0, 'priceManwon': 0, 'areaM2': 0, 'pricePerPyeongManwon': 0, 'floor': 0, 'buildYear': 0}
- 해제 제외 28건, 해제 2건
- 월 요약: [{'type': 'monthlySummary', 'districtCode': '11110', 'dealMonth': '202610', 'deals': 28, 'medianPriceManwon': 86850.0, 'meanPriceManwon': 85666.8, 'minPriceManwon': 11000, 'maxPriceManwon': 260000, 'medianPricePerPyeongManwon': 4277.5, 'cancelledDeals': 2, 'source': '국토교통부 아파트 매매 실거래가 자료 (data.go.kr)'}]
- 원본에서 따로 계산한 값(건수 28, 중앙값 86850.0, 최저 11000, 최고 260000)과 일치: 예
- 단지·면적별 요약 24묶음

정리된 거래 예시 1건:

```
{'dealDate': '2026-10-02', 'dealMonth': '202610', 'districtCode': '11110', 'legalDong': '숭인동', 'lotNumber': '76', 'apartment': '롯데캐슬천지인', 'building': None, 'floor': 21, 'buildYear': 2004, 'priceManwon': 130000, 'priceKrw': 1300000000, 'areaM2': 111.73, 'areaPyeong': 33.8, 'pricePerM2Manwon': 1163.5, 'pricePerPyeongManwon': 3846.3, 'dealMethod': 'brokered', 'sellerType': 'individual', 'buyerType': 'individual', 'agentDistrict': '서울 종로구', 'isCancelled': False, 'cancelledOn': None, 'registeredOn': None, 'landLeasehold': False, 'source': '국토교통부 아파트 매매 실거래가 자료 (data.go.kr)'}
```

## 아파트 전월세 실거래가 API 시험 (같은 키, 2026년 10월)

- 서울 종로구(11110): 실패 — HTTP 403: 인증키가 거부되었습니다. 키와 활용신청 상태를 확인하세요. (<?xml version="1.0" encoding="UTF-8"?> <OpenAPI_ServiceResponse> <cmmMsgHeader>   <errMsg>SERVICE_KEY_IS_NOT_REGISTERED_)

## 개편 지역 새 지역코드 찾기 (2026년 10월 매매 응답의 중개사 소재지 기준)

거래가 1건 이상 나온 코드만 적는다. 이미 확인된 코드는 건너뛴다.

| 코드 | 거래 건수 | 가장 많은 중개사 소재지 | 비율 | 응답의 sggCd 모두 일치 |
|---|---|---|---|---|
| 41590 | 실패: 연결 실패: RemoteDisconnected: Remote end closed connection with | | | |
| 41591 | 실패: 연결 실패: RemoteDisconnected: Remote end closed connection with | | | |
| 41593 | 193 | 경기 화성시 효행구 | 92% | 예 |
| 41595 | 412 | 경기 화성시 병점구 | 85% | 예 |
| 41596 | 실패: 연결 실패: RemoteDisconnected: Remote end closed connection with | | | |
| 41597 | 379 | 경기 화성시 동탄구 | 93% | 예 |
| 28120 | 실패: 연결 실패: RemoteDisconnected: Remote end closed connection with | | | |
| 28125 | 68 | 인천 제물포구 | 92% | 예 |
| 28140 | 실패: 연결 실패: RemoteDisconnected: Remote end closed connection with | | | |
| 28155 | 실패: 연결 실패: RemoteDisconnected: Remote end closed connection with | | | |
| 28210 | 실패: 연결 실패: URLError: <urlopen error _ssl.c:1063: The handshake o | | | |
| 28220 | 실패: 연결 실패: RemoteDisconnected: Remote end closed connection with | | | |
| 28270 | 실패: 연결 실패: RemoteDisconnected: Remote end closed connection with | | | |
| 28275 | 278 | 인천 서해구 | 93% | 예 |
| 28280 | 실패: 연결 실패: RemoteDisconnected: Remote end closed connection with | | | |
| 28290 | 349 | 인천 검단구 | 92% | 예 |
| 28295 이후 | 시간 제한(150초)으로 중단 | | | |

- 살펴본 코드 46개 중 거래가 있는 코드 6개

## 사이트용 요약 만들기 시험 (종로구, 2026년 10월)

- 거래 28건, 단지·면적 24묶음, 파일 크기 4073바이트, 호출 1회, 중단 사유 None
- 위 검산의 해제 제외 건수·묶음 수와 일치: 예
- 첫 묶음: {'dong': '내수동', 'apt': '세종로대우', 'area': 67, 'built': 1994, 'deals': 1, 'median': 94000, 'min': 94000, 'max': 94000, 'latestDate': '2026-10-13', 'latest': 94000}
