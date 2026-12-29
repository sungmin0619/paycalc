"""공공데이터 API 해외 서버 호출 시험. 키는 출력·기록하지 않는다."""
import os, sys, time, urllib.request, urllib.parse, urllib.error, xml.etree.ElementTree as ET, datetime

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

# ── 아파트 전월세 실거래가 API가 같은 키로 호출되는지 시험 ──
RENT_URL = "https://apis.data.go.kr/1613000/RTMSDataSvcAptRent/getRTMSDataSvcAptRent"

def implied_rates(raw):
    """같은 단지·면적에서 신규 전세와 신규 월세가 함께 있는 묶음의 실제 전환율(연 %) 목록.
    전환율 = 월세 × 12 ÷ (전세 보증금 중앙값 − 월세 보증금) × 100"""
    import statistics, collections
    groups = collections.defaultdict(lambda: {"j": [], "w": []})
    for r in raw:
        if (r.get("contractType") or "").strip() == "갱신":
            continue
        dep, rent, area = rtms._int(r.get("deposit")), rtms._int(r.get("monthlyRent")), rtms._float(r.get("excluUseAr"))
        if dep is None or rent is None or area is None:
            continue
        g = groups[(r.get("umdNm", ""), r.get("aptNm", ""), round(area))]
        (g["w"] if rent > 0 else g["j"]).append((dep, rent))
    rates, both = [], 0
    for g in groups.values():
        if not g["j"] or not g["w"]:
            continue
        both += 1
        jm = statistics.median(d for d, _ in g["j"])
        rates += [rent * 12 / (jm - dep) * 100 for dep, rent in g["w"] if jm > dep]
    return rates, both, len(groups)

if key:
    lines += ["", "## 아파트 전월세 실거래가 API 시험 (같은 키, 2026년 10월)", ""]
    try:
        import statistics, collections
        for code, name in (("11110", "서울 종로구"), ("11350", "서울 노원구")):
            try:
                raw, total, calls = rtms.fetch_month(key, code, "202610", base_url=RENT_URL, timeout=15, retries=1)
            except Exception as e:
                lines.append(f"- {name}({code}): 실패 — {scrub(str(e))[:200]}")
                break
            lines.append(f"- {name}({code}): 전체 {total}건 중 {len(raw)}건 수신, 호출 {calls}회")
            if not raw:
                continue
            if code == "11110":
                fields = sorted({k for r in raw for k in r})
                lines.append(f"- 원본 항목 이름({len(fields)}개): {', '.join(fields)}")
                for f in ("contractType", "useRRRight", "contractTerm"):
                    cnt = collections.Counter((r.get(f, "") or "(빈값)") for r in raw)
                    lines.append(f"- {f} 값 분포: " + ", ".join(f"{k}={v}" for k, v in cnt.most_common(5)))
                ex = {k: raw[0].get(k, "") for k in ("umdNm", "aptNm", "excluUseAr", "deposit", "monthlyRent", "dealYear", "dealMonth", "dealDay", "contractType", "preDeposit", "preMonthlyRent")}
                lines.append(f"- 첫 항목 예시: {scrub(str(ex))}")
            wol = [r for r in raw if (rtms._int(r.get("monthlyRent")) or 0) > 0]
            bad = sum(1 for r in raw if rtms._int(r.get("deposit")) is None or rtms._int(r.get("monthlyRent")) is None)
            rates, both, ngroups = implied_rates(raw)
            lines.append(f"  - 전세 {len(raw) - len(wol)}건, 월세 {len(wol)}건, 보증금·월세를 숫자로 못 읽은 것 {bad}건")
            lines.append(f"  - 단지·면적 묶음 {ngroups}개 중 신규 전세와 신규 월세가 함께 있는 묶음 {both}개, 전환율을 계산할 수 있는 월세 {len(rates)}건"
                         + (f", 전환율 중앙값 연 {statistics.median(rates):.2f}% (최저 {min(rates):.2f}%, 최고 {max(rates):.2f}%)" if rates else ""))
            time.sleep(0.2)
    except Exception as e:
        lines.append("- 시험 실패: " + scrub(type(e).__name__ + ": " + str(e)))

# ── 행정구역 개편 지역(화성시·인천)의 새 지역코드 찾기 + 사이트용 요약 만들기 시험 ──
if key:
    lines += ["", "## 개편 지역 새 지역코드 찾기 (2026년 10월 매매 응답의 중개사 소재지 기준)", "",
              "거래가 1건 이상 나온 코드만 적는다. 이미 확인된 코드는 건너뛴다.", "",
              "| 코드 | 거래 건수 | 가장 많은 중개사 소재지 | 비율 | 응답의 sggCd 모두 일치 |", "|---|---|---|---|---|"]
    try:
        import json, tempfile, collections
        here = os.path.dirname(os.path.abspath(__file__))
        sys.path.insert(0, here)
        with open(os.path.join(here, "districts.json"), encoding="utf-8") as f:
            known_codes = {d["code"] for d in json.load(f)["districts"]}
        scan = [str(n) for n in range(41590, 41600)] + [str(n) for n in range(28100, 28300, 5)]
        # 지난 실행에서 접속이 끊겨 못 본 코드를 먼저 본다.
        first = ["41590", "41591", "41596", "28120", "28140", "28155", "28210", "28220", "28270", "28280", "28295"]
        scan = first + [c for c in scan if c not in first]
        tried = hits = failed_calls = 0
        retry_left = {}
        scan_started = time.time()
        queue = list(scan)
        while queue:
            code = queue.pop(0)
            if code in known_codes:
                continue
            if time.time() - scan_started > 200:
                lines.append(f"| {code} 이후 | 시간 제한(200초)으로 중단 | | | |")
                break
            tried += 1
            try:
                raw, total, _ = rtms.fetch_month(key, code, "202610", timeout=10, retries=1)
            except Exception as e:
                failed_calls += 1
                # 접속이 끊긴 코드는 맨 뒤에서 한 번만 다시 본다.
                if retry_left.setdefault(code, 1) > 0:
                    retry_left[code] -= 1
                    queue.append(code)
                else:
                    lines.append(f"| {code} | 실패(2번): {scrub(str(e))[:60]} | | | |")
                continue
            time.sleep(0.2)
            if not raw:
                continue
            hits += 1
            toks = collections.Counter(t.strip() for r in raw for t in (r.get("estateAgentSggNm") or "").split(",") if t.strip())
            top, cnt = (toks.most_common(1) or [("", 0)])[0]
            share = cnt / sum(toks.values()) if toks else 0
            same_cd = all(r.get("sggCd") == code for r in raw)
            lines.append(f"| {code} | {total} | {top} | {share:.0%} | {'예' if same_cd and len(raw) == total else '아니오'} |")
        lines += ["", f"- 호출 {tried}번 중 접속 실패 {failed_calls}번, 거래가 있는 코드 {hits}개"]
        import build_site_data
        with tempfile.TemporaryDirectory() as tmp:
            info = build_site_data.build(key, [{"code": "11110", "name": "종로구"}], ["202610"], tmp, log=lambda m: None)
            with open(os.path.join(tmp, "11110.json"), encoding="utf-8") as f:
                text = f.read()
            j = json.loads(text)
        lines += ["", "## 사이트용 요약 만들기 시험 (종로구, 2026년 10월)", "",
                  f"- 거래 {j['deals']}건, 단지·면적 {len(j['complexes'])}묶음, 파일 크기 {len(text.encode('utf-8'))}바이트, 호출 {info['apiCalls']}회, 중단 사유 {info['stoppedBy']}",
                  f"- 위 검산의 해제 제외 건수·묶음 수와 일치: {'예' if j['deals'] == len(live) and len(j['complexes']) == len(rtms.summarize_complex(rows)) else '아니오'}",
                  f"- 첫 묶음: {scrub(str(j['complexes'][0]))}"]
    except Exception as e:
        lines.append("- 대조 실패: " + scrub(type(e).__name__ + ": " + str(e)))

os.makedirs("checks", exist_ok=True)
text = scrub("\n".join(lines) + "\n")
with open("checks/api-check.md", "w", encoding="utf-8") as f:
    f.write(text)
print(text)
