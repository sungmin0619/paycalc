"""국토교통부 아파트 매매 실거래가 자료(공공데이터포털 오픈API) 수신·정리 모듈.

표준 라이브러리만 사용한다. 인증키는 어디에도 출력·기록하지 않는다.
출처: 국토교통부, 공공데이터포털(data.go.kr) "국토교통부_아파트 매매 실거래가 자료"
"""
import datetime
import re
import statistics
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

BASE_URL = "https://apis.data.go.kr/1613000/RTMSDataSvcAptTrade/getRTMSDataSvcAptTrade"
SOURCE = "국토교통부 아파트 매매 실거래가 자료 (data.go.kr)"
M2_PER_PYEONG = 400 / 121  # 1평 = 400/121 ㎡ (약 3.3058㎡)
OK_CODES = ("000", "00")
RETRY_CODES = ("04", "05")   # 일시적 연계 오류
LIMIT_CODE = "22"            # 일일 호출 허용량 초과

DEAL_METHOD = {"중개거래": "brokered", "직거래": "direct"}
PARTY_TYPE = {"개인": "individual", "법인": "corporation", "공공기관": "public", "기타": "other"}


class ApiError(Exception):
    """API가 오류를 돌려줬을 때. 메시지에 키가 들어가지 않도록 scrub 후 만든다."""

    def __init__(self, message, code=None):
        super().__init__(message)
        self.code = code


def normalize_key(key):
    """인코딩 키(%)든 디코딩 키든 받아서 디코딩된 형태로 맞춘다."""
    k = (key or "").strip()
    if "%" in k:
        k = urllib.parse.unquote(k)
    return k


def scrub(text, key):
    """문자열에서 인증키(원문·인코딩 형태)를 가린다."""
    text = str(text)
    k = normalize_key(key)
    if not k:
        return text
    for form in {k, urllib.parse.quote(k, safe=""), urllib.parse.quote_plus(k), (key or "").strip()}:
        if form:
            text = text.replace(form, "[KEY]")
    return text


def month_range(start, end):
    """'YYYYMM' 두 개를 받아 그 사이의 모든 달을 순서대로 돌려준다."""
    for v in (start, end):
        if not re.fullmatch(r"\d{6}", str(v)) or not 1 <= int(str(v)[4:]) <= 12:
            raise ValueError(f"월은 YYYYMM 형식이어야 합니다: {v}")
    y, m = int(start[:4]), int(start[4:])
    ey, em = int(end[:4]), int(end[4:])
    if (y, m) > (ey, em):
        raise ValueError("시작 월이 끝 월보다 늦습니다.")
    out = []
    while (y, m) <= (ey, em):
        out.append(f"{y:04d}{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def parse_response(body):
    """XML 응답 → (결과코드, 메시지, 전체 건수, 원본 항목 목록)."""
    try:
        root = ET.fromstring(body)
    except ET.ParseError:
        raise ApiError("응답이 XML이 아닙니다: " + body[:120].replace("\n", " "))
    def first(*tags):
        for t in tags:
            el = next(root.iter(t), None)
            if el is not None and (el.text or "").strip():
                return el.text.strip()
        return ""
    code = first("resultCode", "returnReasonCode")
    msg = first("resultMsg", "returnAuthMsg", "errMsg")
    total = first("totalCount")
    items = [{c.tag: (c.text or "").strip() for c in it} for it in root.iter("item")]
    return code, msg, int(total) if total.isdigit() else None, items


def fetch_page(key, lawd_cd, deal_ymd, page_no=1, num_rows=1000, base_url=BASE_URL,
               timeout=30, retries=3, opener=urllib.request.urlopen, sleep=time.sleep):
    """한 페이지를 받아 (원본 항목 목록, 전체 건수)를 돌려준다."""
    params = {"serviceKey": normalize_key(key), "LAWD_CD": str(lawd_cd), "DEAL_YMD": str(deal_ymd),
              "pageNo": str(page_no), "numOfRows": str(num_rows)}
    url = base_url + "?" + urllib.parse.urlencode(params)
    last = None
    for attempt in range(retries):
        if attempt:
            sleep(2 ** attempt)
        try:
            with opener(url, timeout=timeout) as r:
                body = r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", "replace")[:120].replace("\n", " ")
            last = ApiError(scrub(f"HTTP {e.code}: {detail}", key), code=str(e.code))
            if e.code in (401, 403):
                raise ApiError(scrub(f"HTTP {e.code}: 인증키가 거부되었습니다. 키와 활용신청 상태를 확인하세요. ({detail})", key),
                               code=str(e.code))
            if e.code < 500 and e.code != 429:
                raise last
            continue
        except Exception as e:  # 연결 실패, 시간 초과
            last = ApiError(scrub(f"연결 실패: {type(e).__name__}: {e}", key))
            continue
        code, msg, total, items = parse_response(body)
        if code in OK_CODES or (code == "" and total is not None):
            return items, total if total is not None else len(items)
        if code == "03":  # 데이터 없음
            return [], 0
        last = ApiError(scrub(f"API 오류 {code}: {msg}", key), code=code)
        if code not in RETRY_CODES:
            raise last
    raise last


def fetch_month(key, lawd_cd, deal_ymd, num_rows=1000, delay=0.0, sleep=time.sleep, **kw):
    """한 지역·한 달의 모든 거래를 페이지를 넘겨 가며 받는다. (원본 항목 목록, 전체 건수, 호출 수)"""
    items, page, calls = [], 1, 0
    while True:
        got, total = fetch_page(key, lawd_cd, deal_ymd, page_no=page, num_rows=num_rows, sleep=sleep, **kw)
        calls += 1
        items += got
        if not got or len(items) >= total:
            return items, total, calls
        page += 1
        if delay:
            sleep(delay)


def _int(s):
    s = re.sub(r"[,\s]", "", s or "")
    return int(s) if re.fullmatch(r"-?\d+", s) else None


def _float(s):
    try:
        return float((s or "").replace(",", "").strip())
    except ValueError:
        return None


def parse_date(s):
    """'25.01.15', '2025.01.15', '2025-01-15', '20250115' → 'YYYY-MM-DD'. 못 읽으면 None."""
    s = (s or "").strip()
    if not s:
        return None
    m = re.fullmatch(r"(\d{2}|\d{4})[.\-/](\d{1,2})[.\-/](\d{1,2})", s) or re.fullmatch(r"(\d{4})(\d{2})(\d{2})", s)
    if not m:
        return None
    y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
    if y < 100:
        y += 2000
    try:
        return datetime.date(y, mo, d).isoformat()
    except ValueError:
        return None


def normalize(raw):
    """API 원본 항목 하나를 분석하기 좋은 형태로 바꾼다. 원본에 없는 값은 None."""
    price = _int(raw.get("dealAmount"))
    area = _float(raw.get("excluUseAr"))
    y, m, d = _int(raw.get("dealYear")), _int(raw.get("dealMonth")), _int(raw.get("dealDay"))
    try:
        deal_date = datetime.date(y, m, d).isoformat()
    except (TypeError, ValueError):
        deal_date = None
    pyeong = area / M2_PER_PYEONG if area else None
    cancel_raw = raw.get("cdealDay", "")
    cancelled = bool((raw.get("cdealType") or "").strip() or cancel_raw.strip())
    method, seller, buyer = raw.get("dealingGbn", ""), raw.get("slerGbn", ""), raw.get("buyerGbn", "")
    return {
        "dealDate": deal_date,
        "dealMonth": f"{y:04d}{m:02d}" if y and m else None,
        "districtCode": raw.get("sggCd") or None,
        "legalDong": raw.get("umdNm") or None,
        "lotNumber": raw.get("jibun") or None,
        "apartment": raw.get("aptNm") or None,
        "building": raw.get("aptDong") or None,
        "floor": _int(raw.get("floor")),
        "buildYear": _int(raw.get("buildYear")),
        "priceManwon": price,
        "priceKrw": price * 10000 if price is not None else None,
        "areaM2": area,
        "areaPyeong": round(pyeong, 2) if pyeong else None,
        "pricePerM2Manwon": round(price / area, 1) if price is not None and area else None,
        "pricePerPyeongManwon": round(price / pyeong, 1) if price is not None and pyeong else None,
        "dealMethod": DEAL_METHOD.get(method, method or None),
        "sellerType": PARTY_TYPE.get(seller, seller or None),
        "buyerType": PARTY_TYPE.get(buyer, buyer or None),
        "agentDistrict": raw.get("estateAgentSggNm") or None,
        "isCancelled": cancelled,
        "cancelledOn": parse_date(cancel_raw) or (cancel_raw.strip() or None),
        "registeredOn": parse_date(raw.get("rgstDate")) or ((raw.get("rgstDate") or "").strip() or None),
        "landLeasehold": {"Y": True, "N": False}.get((raw.get("landLeaseholdGbn") or "").strip().upper()),
        "source": SOURCE,
    }


def _stats(rows):
    prices = [r["priceManwon"] for r in rows if r["priceManwon"] is not None]
    pp = [r["pricePerPyeongManwon"] for r in rows if r["pricePerPyeongManwon"] is not None]
    return {
        "deals": len(rows),
        "medianPriceManwon": statistics.median(prices) if prices else None,
        "meanPriceManwon": round(statistics.fmean(prices), 1) if prices else None,
        "minPriceManwon": min(prices) if prices else None,
        "maxPriceManwon": max(prices) if prices else None,
        "medianPricePerPyeongManwon": round(statistics.median(pp), 1) if pp else None,
    }


def summarize_monthly(rows, cancelled_counts=None):
    """지역·월별 요약. 해제된 거래는 통계에서 빼고 건수만 따로 센다.

    cancelled_counts: collect()가 돌려준 info["cancelledByMonth"]. 해제 거래를 빼고 받았을 때도 건수를 맞추기 위한 값.
    """
    groups = {}
    for r in rows:
        groups.setdefault((r["districtCode"], r["dealMonth"]), []).append(r)
    out = []
    for (code, month), g in sorted(groups.items(), key=lambda kv: (kv[0][0] or "", kv[0][1] or "")):
        live = [r for r in g if not r["isCancelled"]]
        row = {"type": "monthlySummary", "districtCode": code, "dealMonth": month}
        row.update(_stats(live))
        row["cancelledDeals"] = (cancelled_counts.get(f"{code}|{month}", 0) if cancelled_counts is not None
                                 else len(g) - len(live))
        row["source"] = SOURCE
        out.append(row)
    return out


def summarize_complex(rows):
    """단지·전용면적(㎡ 반올림)별 요약. 해제된 거래는 뺀다."""
    groups = {}
    for r in rows:
        if r["isCancelled"]:
            continue
        key = (r["districtCode"], r["legalDong"], r["apartment"], round(r["areaM2"]) if r["areaM2"] else None)
        groups.setdefault(key, []).append(r)
    out = []
    for (code, dong, apt, area), g in sorted(groups.items(), key=lambda kv: tuple(str(x) for x in kv[0])):
        latest = max(g, key=lambda r: r["dealDate"] or "")
        row = {"type": "complexSummary", "districtCode": code, "legalDong": dong, "apartment": apt,
               "areaM2Rounded": area, "buildYear": latest["buildYear"]}
        row.update(_stats(g))
        row["latestDealDate"] = latest["dealDate"]
        row["latestPriceManwon"] = latest["priceManwon"]
        row["source"] = SOURCE
        out.append(row)
    return out


def collect(key, district_codes, months, include_cancelled=False, max_items=None, delay=0.0,
            log=lambda msg: None, **kw):
    """여러 지역·여러 달을 받아 정리한다. 일일 한도(22)에 걸리면 그때까지 받은 것으로 멈춘다.

    돌려주는 값: (정리된 거래 목록, 실행 정보)
    """
    rows, info = [], {"apiCalls": 0, "reported": 0, "received": 0, "cancelledExcluded": 0,
                      "stoppedBy": None, "mismatches": [], "cancelledByMonth": {}}
    for code in district_codes:
        code = str(code).strip()
        if not re.fullmatch(r"\d{5}", code):
            raise ValueError(f"지역코드는 법정동코드 앞 5자리 숫자여야 합니다: {code}")
    for code in district_codes:
        for month in months:
            try:
                raw, total, calls = fetch_month(key, str(code).strip(), month, delay=delay, **kw)
            except ApiError as e:
                if e.code == LIMIT_CODE:
                    info["stoppedBy"] = "dailyLimit"
                    log("일일 호출 허용량을 넘어 여기서 멈춥니다.")
                    return rows, info
                raise
            info["apiCalls"] += calls
            info["reported"] += total
            info["received"] += len(raw)
            if len(raw) != total:
                info["mismatches"].append({"districtCode": code, "dealMonth": month, "reported": total, "received": len(raw)})
            for item in raw:
                row = normalize(item)
                if row["isCancelled"]:
                    k = f"{row['districtCode']}|{row['dealMonth']}"
                    info["cancelledByMonth"][k] = info["cancelledByMonth"].get(k, 0) + 1
                    if not include_cancelled:
                        info["cancelledExcluded"] += 1
                        continue
                rows.append(row)
                if max_items and len(rows) >= max_items:
                    info["stoppedBy"] = "maxItems"
                    return rows, info
            log(f"{code} {month}: {len(raw)}건 수신")
            if delay:
                kw.get("sleep", time.sleep)(delay)
    return rows, info
