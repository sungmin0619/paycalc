"""build_site_data 검산(가짜 응답). 실행: python3 scripts/test_build_site_data.py"""
import datetime, io, json, os, sys, tempfile, unittest, urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_site_data as b  # noqa: E402

KEY = "abc+DEF/ghi=="


def item(**kw):
    base = dict(aptNm="가나아파트", buildYear="2004", dealAmount="100,000", dealDay="2", dealMonth="10", dealYear="2026",
                dealingGbn="중개거래", excluUseAr="84.99", floor="7", jibun="1-1", sggCd="11110", umdNm="사직동",
                cdealDay="", cdealType="")
    base.update(kw)
    return "<item>" + "".join(f"<{k}>{v}</{k}>" for k, v in base.items()) + "</item>"


def body(items, code="000", total=None):
    return (f"<response><header><resultCode>{code}</resultCode><resultMsg>x</resultMsg></header><body><items>"
            f"{''.join(items)}</items><totalCount>{len(items) if total is None else total}</totalCount></body></response>")


class R(io.BytesIO):
    def __enter__(self): return self
    def __exit__(self, *a): return False


def opener_for(pages, seen):
    def opener(url, timeout=None):
        seen.append(url)
        q = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)
        if q["pageNo"][0] != "1":   # 둘째 쪽부터는 빈 응답
            return R(body([], total=5).encode())
        return R(pages.get((q["LAWD_CD"][0], q["DEAL_YMD"][0]), body([])).encode())
    return opener


class T(unittest.TestCase):
    def test_recent_months(self):
        self.assertEqual(b.recent_months(3, datetime.date(2026, 12, 18)), ["202610", "202611", "202612"])
        self.assertEqual(b.recent_months(3, datetime.date(2027, 1, 5)), ["202611", "202612", "202701"])
        self.assertEqual(b.recent_months(1, datetime.date(2027, 2, 1)), ["202702"])

    def test_build(self):
        pages = {
            ("11110", "202610"): body([item(), item(dealAmount="120,000", dealDay="20"),
                                       item(dealAmount="999,999", cdealType="O", cdealDay="26.11.01"),
                                       item(aptNm="다라빌", excluUseAr="59.5", dealAmount="50,000")]),
            ("11110", "202611"): body([item(dealAmount="90,000", dealMonth="11", dealDay="5")]),
            ("11140", "202610"): body([], code="22"),   # 일일 한도 초과
        }
        seen, logs = [], []
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "11140.json"), "w", encoding="utf-8") as f:   # 예전에 만든 파일
                json.dump({"districtCode": "11140", "districtName": "중구", "deals": 7, "complexes": [], "months": ["202609"],
                           "updated": "2026-12-01"}, f)
            info = b.build(KEY, [{"code": "11110", "name": "종로구"}, {"code": "11140", "name": "중구"},
                                 {"code": "11170", "name": "용산구"}],
                           ["202610", "202611"], d, today=datetime.date(2026, 12, 18), log=logs.append,
                           opener=opener_for(pages, seen), sleep=lambda s: None)
            j = json.load(open(os.path.join(d, "11110.json"), encoding="utf-8"))
            idx = json.load(open(os.path.join(d, "index.json"), encoding="utf-8"))
            old = json.load(open(os.path.join(d, "11140.json"), encoding="utf-8"))
            files = sorted(os.listdir(d))
            text = "".join(open(os.path.join(d, f), encoding="utf-8").read() for f in files)
        # 손계산: 가나아파트 85㎡ = 100,000 / 120,000 / 90,000(11월) → 3건, 중앙값 100,000, 최근 11-05 90,000. 해제 1건 제외.
        self.assertEqual([(c["apt"], c["area"], c["deals"], c["median"], c["min"], c["max"], c["latestDate"], c["latest"])
                          for c in j["complexes"]],
                         [("가나아파트", 85, 3, 100000, 90000, 120000, "2026-11-05", 90000),
                          ("다라빌", 60, 1, 50000, 50000, 50000, "2026-10-02", 50000)])
        self.assertEqual((j["deals"], j["updated"], j["months"], j["districtName"]), (4, "2026-12-18", ["202610", "202611"], "종로구"))
        self.assertNotIn("jibun", text); self.assertNotIn("1-1", text)
        # 한도에 걸린 지역은 기존 파일 유지, 그 뒤 지역은 호출하지 않음
        self.assertEqual(old["deals"], 7)
        self.assertEqual(info["stoppedBy"], "dailyLimit"); self.assertEqual(info["skipped"], ["11140"])
        self.assertEqual(files, ["11110.json", "11140.json", "index.json"])
        self.assertFalse(any("11170" in u for u in seen))
        self.assertEqual([(x["code"], x["deals"]) for x in idx["districts"]], [("11110", 4), ("11140", 7)])
        # 키가 파일·로그 어디에도 없음
        for form in (KEY, urllib.parse.quote(KEY, safe=""), urllib.parse.quote_plus(KEY)):
            self.assertNotIn(form, text); self.assertNotIn(form, "".join(map(str, logs)))

    def test_incomplete_month_keeps_old_file(self):
        pages = {("11110", "202610"): body([item()], total=5)}   # 5건이라는데 1건만 옴
        with tempfile.TemporaryDirectory() as d:
            info = b.build(KEY, [{"code": "11110", "name": "종로구"}], ["202610"], d, log=lambda m: None,
                           opener=opener_for(pages, []), sleep=lambda s: None)
            self.assertFalse(os.path.exists(os.path.join(d, "11110.json")))
        self.assertEqual(info["stoppedBy"], "mismatch")


if __name__ == "__main__":
    unittest.main()
