# Korea Apartment Sales: Official Records + Price Summaries

Every apartment sale reported in South Korea, taken from the official open API of the
Ministry of Land, Infrastructure and Transport (국토교통부) on [data.go.kr](https://www.data.go.kr/data/15126469/openapi.do),
returned as clean JSON **together with ready-made price summaries**.

Most tools hand you raw rows. This one also answers the questions people actually ask:

- How many apartments sold in this district last month, and at what median price?
- What is the median price per pyeong (평)?
- What did each complex and each floor-area size last sell for?

No scraping and no proxy: this is the government's own API.

## You need your own free key

The Actor calls the government API with a key issued to you. It does not share anyone else's key.

1. Sign up at [data.go.kr](https://www.data.go.kr).
2. Search for **국토교통부_아파트 매매 실거래가 자료** and press **활용신청**. Approval is automatic and free; the development key allows 10,000 calls a day.
3. Paste the key into `serviceKey`. Either the Encoding or the Decoding key works.

The key is a secret input. It is never written to the log, the dataset or the key-value store.

## Input

| Field | Meaning |
|---|---|
| `serviceKey` | Your data.go.kr key (required). |
| `districtCodes` | Five-digit district codes: the first five digits of the legal-dong code (법정동코드). Example: `11110` = Jongno-gu, Seoul. Look codes up at [code.go.kr](https://www.code.go.kr) (법정동코드 목록조회). |
| `startMonth`, `endMonth` | Contract months as `YYYYMM`. Empty start = current month in Korea. Empty end = same as start. |
| `outputMode` | `transactions`, `monthlySummary` or `complexSummary`: which one goes into the dataset. |
| `includeCancelled` | Include cancelled contracts in `transactions`. Default: left out. Summaries never count them. |
| `maxItems` | Stop after this many transactions. `0` = no limit. |
| `requestDelayMs` | Pause between API calls. |

One API call covers one district and one month (up to 1,000 sales). Twelve months of one district is 12 calls.

## Output

### `transactions` (one row per sale)

```json
{
  "dealDate": "2026-10-02",
  "dealMonth": "202610",
  "districtCode": "11110",
  "legalDong": "사직동",
  "lotNumber": "9",
  "apartment": "…",
  "building": null,
  "floor": 7,
  "buildYear": 2004,
  "priceManwon": 130000,
  "priceKrw": 1300000000,
  "areaM2": 111.73,
  "areaPyeong": 33.8,
  "pricePerM2Manwon": 1163.5,
  "pricePerPyeongManwon": 3846.3,
  "dealMethod": "brokered",
  "sellerType": "individual",
  "buyerType": "individual",
  "agentDistrict": "서울 종로구",
  "isCancelled": false,
  "cancelledOn": null,
  "registeredOn": null,
  "landLeasehold": false,
  "source": "국토교통부 아파트 매매 실거래가 자료 (data.go.kr)"
}
```

- Prices are in 만원 (10,000 KRW), the unit the government reports, and also in KRW.
- 1 pyeong = 400/121 ㎡ (about 3.3058 ㎡). `areaM2` is the exclusive-use area (전용면적).
- `dealMethod`, `sellerType`, `buyerType` are translated when the value is known; an unknown value is passed through as the government wrote it.
- `building` (동) is published by the government only after ownership registration, so it is often empty.
- A value the source does not provide is `null`. Nothing is estimated or filled in.

### `monthlySummary` (one row per district and month)

`deals`, `medianPriceManwon`, `meanPriceManwon`, `minPriceManwon`, `maxPriceManwon`,
`medianPricePerPyeongManwon`, `cancelledDeals`. Cancelled contracts are not in the price figures.

### `complexSummary` (one row per complex and floor-area size)

Grouped by district, legal dong, complex name and exclusive area rounded to whole ㎡.
Same price figures as above plus `latestDealDate` and `latestPriceManwon`.

All three are always saved in the key-value store record `SUMMARY`, with run counts
(`apiCalls`, how many records the API reported and how many arrived).

## Limits you should know

- Sales must be reported within 30 days of the contract, so the most recent months keep growing. Run again later for final numbers.
- If your key hits its daily limit, the Actor stops and keeps what it already has. The status message says so.
- A small district can have very few sales in a month. A median of three sales is not a market price.

## Source and terms

Data: Ministry of Land, Infrastructure and Transport, "국토교통부_아파트 매매 실거래가 자료", via the Public Data Portal (data.go.kr). Licence shown on the portal: no restrictions (이용허락범위 제한 없음).
This Actor is an independent tool. It is not made, sponsored or endorsed by the Korean government.
Figures are for reference; check the official register before a real transaction.

## 한국어 안내

국토교통부 아파트 매매 실거래가 공식 오픈API를 본인 인증키로 호출해, 거래 목록과 월별·단지별 가격 요약(건수, 중앙값, 평균, 최저·최고, 평당 중앙값)을 JSON으로 돌려줍니다. 해제된 계약은 요약에서 제외합니다. 인증키는 로그와 결과물에 남지 않습니다.

## Development

```
python3 -m unittest discover -s tests      # in actors/apt-trade
```

Apify source: Git repository `https://github.com/sungmin0619/paycalc#main:actors/apt-trade`.
