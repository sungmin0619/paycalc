# 공공데이터 API 해외 서버 호출 시험

- 실행 시각: 2026-12-25 14:04 KST
- 실행 위치: GitHub Actions 서버(해외)
- 데이터: 국토교통부_아파트 매매 실거래가 자료
- 조건: 서울 종로구(11110), 2026년 10월

- HTTP 상태: 연결 실패
- 판정: 실패

## 응답 앞부분 (키 가림)

```
URLError: <urlopen error timed out>
```

## 가공 모듈 실데이터 검산

- 검산 실패: ApiError: 연결 실패: URLError: <urlopen error timed out>

## 아파트 전월세 실거래가 API 시험 (같은 키, 2026년 10월)

- 서울 종로구(11110): 실패 — 연결 실패: URLError: <urlopen error timed out>

## 개편 지역 새 지역코드 찾기 (2026년 10월 매매 응답의 중개사 소재지 기준)

거래가 1건 이상 나온 코드만 적는다. 이미 확인된 코드는 건너뛴다.

| 코드 | 거래 건수 | 가장 많은 중개사 소재지 | 비율 | 응답의 sggCd 모두 일치 |
|---|---|---|---|---|
| 41590 | 실패: 연결 실패: URLError: <urlopen error timed out> | | | |
| 41591 | 실패: 연결 실패: URLError: <urlopen error timed out> | | | |
| 41592 | 실패: 연결 실패: URLError: <urlopen error timed out> | | | |
| 41593 | 실패: 연결 실패: URLError: <urlopen error timed out> | | | |
| 41594 | 실패: 연결 실패: URLError: <urlopen error timed out> | | | |
| 41595 | 실패: 연결 실패: URLError: <urlopen error timed out> | | | |
| 41596 | 실패: 연결 실패: URLError: <urlopen error timed out> | | | |
| 41597 | 실패: 연결 실패: URLError: <urlopen error timed out> | | | |
| 41598 | 실패: 연결 실패: URLError: <urlopen error timed out> | | | |
| 41599 | 실패: 연결 실패: URLError: <urlopen error timed out> | | | |
| 28100 | 실패: 연결 실패: URLError: <urlopen error timed out> | | | |
| 28105 | 실패: 연결 실패: URLError: <urlopen error timed out> | | | |
| 28110 | 실패: 연결 실패: URLError: <urlopen error timed out> | | | |
| 28115 | 실패: 연결 실패: URLError: <urlopen error timed out> | | | |
| 28120 | 실패: 연결 실패: URLError: <urlopen error timed out> | | | |
| 28125 이후 | 시간 제한(150초)으로 중단 | | | |

- 살펴본 코드 15개 중 거래가 있는 코드 0개
- 대조 실패: FileNotFoundError: [Errno 2] No such file or directory: '/tmp/tmp31uvfaio/11110.json'
