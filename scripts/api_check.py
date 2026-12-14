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

os.makedirs("checks", exist_ok=True)
with open("checks/api-check.md", "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print("\n".join(lines))
