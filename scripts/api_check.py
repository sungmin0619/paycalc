"""공공데이터 API 해외 서버 호출 시험. 키는 출력·기록하지 않는다."""
import os, urllib.request, urllib.parse, urllib.error, xml.etree.ElementTree as ET, datetime

key = os.environ.get("DATA_GO_KR_KEY", "").strip()
base = "https://apis.data.go.kr/1613000/RTMSDataSvcAptTrade/getRTMSDataSvcAptTrade"
lines = ["# 공공데이터 API 해외 서버 호출 시험", ""]
now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).strftime("%Y-%m-%d %H:%M KST")
lines += [f"- 실행 시각: {now}", "- 실행 위치: GitHub Actions 서버(해외)",
          "- 데이터: 국토교통부_아파트 매매 실거래가 자료", "- 조건: 서울 종로구(11110), 2026년 10월", ""]

def scrub(s):
    if not key:
        return s
    for k in (key, urllib.parse.quote(key, safe=""), urllib.parse.quote_plus(key)):
        s = s.replace(k, "[KEY]")
    return s

if not key:
    lines.append("- 결과: 실패 — 저장소 비밀값 DATA_GO_KR_KEY가 비어 있음")
else:
    params = {"serviceKey": key, "LAWD_CD": "11110", "DEAL_YMD": "202610", "numOfRows": "5", "pageNo": "1"}
    url = base + "?" + urllib.parse.urlencode(params)
    status, body = None, ""
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            status, body = r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        status, body = e.code, e.read().decode("utf-8", "replace")
    except Exception as e:
        status, body = "연결 실패", type(e).__name__ + ": " + str(e)
    lines.append(f"- HTTP 상태: {status}")
    found = {}
    items = []
    try:
        root = ET.fromstring(body)
        for el in root.iter():
            if el.tag in ("resultCode", "resultMsg", "returnAuthMsg", "returnReasonCode", "totalCount", "errMsg"):
                found.setdefault(el.tag, (el.text or "").strip())
        for it in root.iter("item"):
            items.append({c.tag: (c.text or "").strip() for c in it})
    except ET.ParseError:
        pass
    for k, v in found.items():
        lines.append(f"- {k}: {scrub(v)}")
    ok = found.get("resultCode") in ("000", "00") and status == 200
    lines.append(f"- 판정: {'성공' if ok else '실패'}")
    if items:
        lines += ["", "## 받아온 거래 예시 (최대 3건)", "", "| 단지 | 거래금액(만원) | 전용면적 | 계약일 |", "|---|---|---|---|"]
        for it in items[:3]:
            day = f"{it.get('dealYear','')}-{it.get('dealMonth','')}-{it.get('dealDay','')}"
            lines.append(f"| {it.get('aptNm','')} | {it.get('dealAmount','')} | {it.get('excluUseAr','')} | {day} |")
    if not ok:
        lines += ["", "## 응답 앞부분 (키 가림)", "", "```", scrub(body[:600]), "```"]

# ── 가공 모듈(actors/apt-trade/src/rtms.py)을 실제 데이터로 검산 ──
if key:
    lines += ["", "## 가공 모듈 실데이터 검산", ""]
    try:
        import sys, statistics, collections
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "actors", "apt-trade", "src"))
        import rtms
        raw, total, calls = rtms.fetch_month(key, "11110", "202610")
        raw_small, total_small, calls_small = rtms.fetch_month(key, "11110", "202610", num_rows=10)
        rows = [rtms.normalize(r) for r in raw]
        lines.append(f"- 한 번에 받기: 전체 {total}건 중 {len(raw)}건 수신, 호출 {calls}회")
        lines.append(f"- 10건씩 나눠 받기: 전체 {total_small}건 중 {len(raw_small)}건 수신, 호출 {calls_small}회, "
                     f"두 방식 결과 일치: {'예' if sorted(map(str, raw)) == sorted(map(str, raw_small)) else '아니오'}")
        fields = sorted({k for r in raw for k in r})
        lines.append(f"- 원본 항목 이름({len(fields)}개): {', '.join(fields)}")
        known = set(rtms.normalize.__code__.co_consts) | {"dealYear", "dealMonth", "dealDay"}
        lines.append(f"- 가공에서 쓰지 않는 원본 항목: {', '.join(f for f in fields if f not in known) or '없음'}")
        for f in ("cdealType", "dealingGbn", "slerGbn", "buyerGbn", "landLeaseholdGbn"):
            c = collections.Counter(r.get(f, "") or "(빈값)" for r in raw)
            lines.append(f"- {f} 값 분포: " + ", ".join(f"{scrub(k)}={v}" for k, v in c.most_common(6)))
        for f, out in (("cdealDay", "cancelledOn"), ("rgstDate", "registeredOn")):
            vals = [r.get(f, "") for r in raw if r.get(f, "")]
            bad = [v for v in vals if rtms.parse_date(v) is None]
            lines.append(f"- {f}: 값 있는 것 {len(vals)}건, 예시 {vals[:3]}, 날짜로 못 읽은 것 {len(bad)}건 {bad[:3]}")
        miss = {f: sum(1 for r in rows if r[f] is None) for f in ("dealDate", "priceManwon", "areaM2", "pricePerPyeongManwon", "floor", "buildYear")}
        lines.append(f"- 정리 후 빈값 건수: {miss}")
        live = [r for r in rows if not r["isCancelled"]]
        direct = [int(r["dealAmount"].replace(",", "")) for r in raw if not (r.get("cdealType") or r.get("cdealDay"))]
        m = rtms.summarize_monthly(rows)
        lines.append(f"- 해제 제외 {len(live)}건, 해제 {len(rows) - len(live)}건")
        lines.append(f"- 월 요약: {m}")
        same = bool(m) and m[0]["medianPriceManwon"] == statistics.median(direct) and m[0]["deals"] == len(direct) \
            and m[0]["minPriceManwon"] == min(direct) and m[0]["maxPriceManwon"] == max(direct)
        lines.append(f"- 원본에서 따로 계산한 값(건수 {len(direct)}, 중앙값 {statistics.median(direct)}, 최저 {min(direct)}, 최고 {max(direct)})과 일치: {'예' if same else '아니오'}")
        lines.append(f"- 단지·면적별 요약 {len(rtms.summarize_complex(rows))}묶음")
        lines += ["", "정리된 거래 예시 1건:", "", "```", scrub(str(rows[0])), "```"]
    except Exception as e:
        lines.append("- 검산 실패: " + scrub(type(e).__name__ + ": " + str(e)))

os.makedirs("checks", exist_ok=True)
text = scrub("\n".join(lines) + "\n")
with open("checks/api-check.md", "w", encoding="utf-8") as f:
    f.write(text)
print(text)
