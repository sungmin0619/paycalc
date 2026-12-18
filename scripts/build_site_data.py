"""사이트용 실거래가 요약 파일 만들기.

지역(시군구)별로 최근 몇 달의 아파트 매매 실거래가를 받아 단지·면적별 요약을 data/apt/<지역코드>.json 으로 저장한다.
인증키는 환경변수 DATA_GO_KR_KEY 에서만 읽고 어디에도 출력·기록하지 않는다.
출처: 국토교통부, 공공데이터포털(data.go.kr) "국토교통부_아파트 매매 실거래가 자료"

실행: python3 scripts/build_site_data.py [--months 3] [--out data/apt] [--districts scripts/districts.json]
"""
import argparse
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "actors", "apt-trade", "src"))
import rtms  # noqa: E402

KST = datetime.timezone(datetime.timedelta(hours=9))


def recent_months(n, today=None):
    """이번 달을 포함해 최근 n개월을 'YYYYMM' 오름차순으로 돌려준다."""
    d = today or datetime.datetime.now(KST).date()
    y, m, out = d.year, d.month, []
    for _ in range(n):
        out.append(f"{y}{m:02d}")
        y, m = (y - 1, 12) if m == 1 else (y, m - 1)
    return out[::-1]


def district_payload(code, name, months, rows, updated):
    """한 지역의 저장 내용. 단지·면적별 요약만 담는다(개별 거래의 동·지번은 담지 않는다)."""
    complexes = [{
        "dong": c["legalDong"], "apt": c["apartment"], "area": c["areaM2Rounded"], "built": c["buildYear"],
        "deals": c["deals"], "median": c["medianPriceManwon"], "min": c["minPriceManwon"], "max": c["maxPriceManwon"],
        "latestDate": c["latestDealDate"], "latest": c["latestPriceManwon"],
    } for c in rtms.summarize_complex(rows) if c["apartment"] and c["latestPriceManwon"] is not None]
    complexes.sort(key=lambda c: (c["dong"] or "", c["apt"], c["area"] or 0))
    return {"districtCode": code, "districtName": name, "months": months, "updated": updated,
            "unit": "만원", "deals": sum(c["deals"] for c in complexes), "complexes": complexes, "source": rtms.SOURCE}


def build(key, districts, months, out_dir, today=None, log=print, **fetch_kw):
    """지역마다 받아서 저장한다. 한 지역을 끝까지 받았을 때만 그 지역 파일을 바꾼다.

    일일 한도에 걸리거나 오류가 나면 그 지역부터는 기존 파일을 그대로 둔다. 돌려주는 값: 실행 정보.
    """
    updated = (today or datetime.datetime.now(KST).date()).isoformat()
    os.makedirs(out_dir, exist_ok=True)
    info = {"written": [], "skipped": [], "apiCalls": 0, "stoppedBy": None}
    for d in districts:
        code, name = str(d["code"]), d["name"]
        try:
            rows, run = rtms.collect(key, [code], months, **fetch_kw)
        except rtms.ApiError as e:
            info["skipped"].append(code)
            info["stoppedBy"] = "error"
            log(rtms.scrub(f"{code} {name}: 오류로 건너뜀 - {e}", key))
            break
        info["apiCalls"] += run["apiCalls"]
        if run["stoppedBy"] or run["mismatches"]:
            info["skipped"].append(code)
            info["stoppedBy"] = run["stoppedBy"] or "mismatch"
            log(f"{code} {name}: 다 받지 못해 기존 파일을 유지합니다.")
            break
        payload = district_payload(code, name, months, rows, updated)
        with open(os.path.join(out_dir, f"{code}.json"), "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
        info["written"].append({"code": code, "name": name, "deals": payload["deals"], "complexes": len(payload["complexes"])})
        log(f"{code} {name}: 거래 {payload['deals']}건, 단지·면적 {len(payload['complexes'])}묶음")
    # 목록 파일은 실제로 있는 지역 파일을 기준으로 다시 만든다.
    index = []
    for d in districts:
        p = os.path.join(out_dir, f"{d['code']}.json")
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                j = json.load(f)
            index.append({"code": j["districtCode"], "name": j["districtName"], "deals": j["deals"],
                          "complexes": len(j["complexes"]), "months": j["months"], "updated": j["updated"]})
    with open(os.path.join(out_dir, "index.json"), "w", encoding="utf-8") as f:
        json.dump({"districts": index, "source": rtms.SOURCE}, f, ensure_ascii=False, separators=(",", ":"))
    return info


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser()
    ap.add_argument("--months", type=int, default=3)
    ap.add_argument("--out", default=os.path.join(here, "..", "data", "apt"))
    ap.add_argument("--districts", default=os.path.join(here, "districts.json"))
    a = ap.parse_args()
    key = os.environ.get("DATA_GO_KR_KEY", "").strip()
    if not key:
        sys.exit("DATA_GO_KR_KEY가 비어 있습니다.")
    with open(a.districts, encoding="utf-8") as f:
        districts = json.load(f)["districts"]
    info = build(key, districts, recent_months(a.months), a.out, delay=0.2)
    print(f"저장 {len(info['written'])}곳, 건너뜀 {len(info['skipped'])}곳, 호출 {info['apiCalls']}회, 중단 사유: {info['stoppedBy']}")
    if not info["written"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
