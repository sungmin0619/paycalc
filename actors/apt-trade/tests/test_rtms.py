"""가공 결과 검산. 실행: python3 -m unittest discover -s tests (actors/apt-trade 폴더에서)"""
import io
import os
import sys
import unittest
import urllib.error
import urllib.parse

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src import rtms  # noqa: E402

KEY = "abc+DEF/ghi=="  # 시험용 가짜 키


def item(**kw):
    base = dict(aptDong="", aptNm="가나아파트", buildYear="2004", buyerGbn="개인", cdealDay="", cdealType="",
                dealAmount="130,000", dealDay="2", dealMonth="10", dealYear="2026", dealingGbn="중개거래",
                estateAgentSggNm="서울 종로구", excluUseAr="111.73", floor="7", jibun="1-1",
                landLeaseholdGbn="N", rgstDate="", sggCd="11110", slerGbn="개인", umdNm="사직동")
    base.update(kw)
    return "<item>" + "".join(f"<{k}>{v}</{k}>" for k, v in base.items()) + "</item>"


def body(items, total=None, code="000", msg="OK"):
    return (f"<response><header><resultCode>{code}</resultCode><resultMsg>{msg}</resultMsg></header>"
            f"<body><items>{''.join(items)}</items><numOfRows>2</numOfRows><pageNo>1</pageNo>"
            f"<totalCount>{len(items) if total is None else total}</totalCount></body></response>")


class FakeResp(io.BytesIO):
    def __enter__(self): return self
    def __exit__(self, *a): return False


def opener_for(pages, seen):
    def opener(url, timeout=None):
        q = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)
        seen.append(q)
        r = pages[(q["LAWD_CD"][0], q["DEAL_YMD"][0], int(q["pageNo"][0]))]
        if isinstance(r, Exception):
            raise r
        return FakeResp(r.encode())
    return opener


class Tests(unittest.TestCase):
    def test_normalize_arithmetic(self):
        r = rtms.normalize(dict(dealAmount="130,000", excluUseAr="111.73", dealYear="2026", dealMonth="10",
                                dealDay="2", floor="7", buildYear="2004", sggCd="11110", umdNm="사직동",
                                aptNm="가나아파트", dealingGbn="중개거래", slerGbn="개인", buyerGbn="법인",
                                landLeaseholdGbn="N", cdealDay="", cdealType="", rgstDate="26.11.05"))
        self.assertEqual(r["dealDate"], "2026-10-02")
        self.assertEqual(r["priceManwon"], 130000)
        self.assertEqual(r["priceKrw"], 1_300_000_000)
        # 손계산: 111.73㎡ ÷ 3.305785 = 33.80평, 130000 ÷ 33.7983… = 3846.3만원/평
        self.assertEqual(r["areaPyeong"], 33.80)
        self.assertAlmostEqual(r["pricePerPyeongManwon"], 130000 / (111.73 * 121 / 400), places=1)
        self.assertEqual(r["pricePerPyeongManwon"], 3846.3)
        self.assertEqual(r["pricePerM2Manwon"], 1163.5)
        self.assertEqual((r["dealMethod"], r["sellerType"], r["buyerType"]), ("brokered", "individual", "corporation"))
        self.assertEqual(r["registeredOn"], "2026-11-05")
        self.assertIs(r["landLeasehold"], False)
        self.assertFalse(r["isCancelled"])

    def test_cancelled_and_odd_values(self):
        r = rtms.normalize(dict(dealAmount=" 85,000 ", excluUseAr="84.99", dealYear="2026", dealMonth="10",
                                dealDay="16", cdealType="O", cdealDay="26.11.01", dealingGbn="신종거래", floor="-1"))
        self.assertTrue(r["isCancelled"])
        self.assertEqual(r["cancelledOn"], "2026-11-01")
        self.assertEqual(r["dealMethod"], "신종거래")   # 모르는 값은 원문 그대로
        self.assertEqual(r["floor"], -1)
        self.assertIsNone(r["landLeasehold"])
        e = rtms.normalize({})                            # 값이 전혀 없어도 죽지 않는다
        self.assertIsNone(e["priceManwon"]); self.assertIsNone(e["dealDate"]); self.assertIsNone(e["pricePerPyeongManwon"])

    def test_dates(self):
        for s, want in [("25.01.15", "2025-01-15"), ("2025-1-5", "2025-01-05"), ("20250115", "2025-01-15"),
                        ("2025.01.15", "2025-01-15"), ("", None), ("25.13.40", None), ("해제", None)]:
            self.assertEqual(rtms.parse_date(s), want, s)

    def test_month_range(self):
        self.assertEqual(rtms.month_range("202611", "202702"), ["202611", "202612", "202701", "202702"])
        self.assertEqual(rtms.month_range("202610", "202610"), ["202610"])
        for bad in [("202613", "202701"), ("202702", "202611"), ("2026-1", "202611")]:
            with self.assertRaises(ValueError):
                rtms.month_range(*bad)

    def test_key_forms_and_scrub(self):
        enc = urllib.parse.quote(KEY, safe="")
        self.assertEqual(rtms.normalize_key(enc), KEY)
        self.assertEqual(rtms.normalize_key(" " + KEY + "\n"), KEY)
        for leaked in (f"x {KEY} y", f"x {enc} y", f"x {urllib.parse.quote_plus(KEY)} y"):
            self.assertNotIn("abc", rtms.scrub(leaked, KEY))
            self.assertNotIn("abc", rtms.scrub(leaked, enc))

    def test_pagination_and_key_encoding(self):
        seen = []
        pages = {("11110", "202610", 1): body([item(), item(aptNm="다라")], total=3),
                 ("11110", "202610", 2): body([item(aptNm="마바")], total=3)}
        raw, total, calls = rtms.fetch_month(urllib.parse.quote(KEY, safe=""), "11110", "202610", num_rows=2,
                                             opener=opener_for(pages, seen))
        self.assertEqual((len(raw), total, calls), (3, 3, 2))
        self.assertEqual(seen[0]["serviceKey"], [KEY])   # 서버에는 한 번만 인코딩되어 디코딩 키로 도착
        self.assertEqual(seen[0]["numOfRows"], ["2"])

    def test_errors(self):
        seen = []
        pages = {("11110", "202610", 1): body([], code="30", msg="SERVICE KEY IS NOT REGISTERED ERROR " + KEY),
                 ("11110", "202611", 1): body([], code="22", msg="LIMITED"),
                 ("11110", "202612", 1): urllib.error.HTTPError("u", 401, "Unauthorized", {}, io.BytesIO(b"Unauthorized")),
                 ("11110", "202701", 1): "Unauthorized"}
        op = opener_for(pages, seen)
        with self.assertRaises(rtms.ApiError) as c:
            rtms.fetch_page(KEY, "11110", "202610", opener=op)
        self.assertEqual(c.exception.code, "30"); self.assertNotIn(KEY, str(c.exception))
        with self.assertRaises(rtms.ApiError) as c:
            rtms.fetch_page(KEY, "11110", "202612", opener=op)
        self.assertEqual(c.exception.code, "401")
        with self.assertRaises(rtms.ApiError):
            rtms.fetch_page(KEY, "11110", "202701", opener=op)
        # 일일 한도: 받은 데까지 돌려주고 멈춤
        pages[("11110", "202610", 1)] = body([item()])
        rows, info = rtms.collect(KEY, ["11110"], ["202610", "202611", "202612"], opener=op)
        self.assertEqual((len(rows), info["stoppedBy"]), (1, "dailyLimit"))
        with self.assertRaises(ValueError):
            rtms.collect(KEY, ["1111"], ["202610"], opener=op)

    def test_retry_then_success(self):
        n = {"i": 0}
        def op(url, timeout=None):
            n["i"] += 1
            if n["i"] == 1:
                raise TimeoutError("slow")
            if n["i"] == 2:
                return FakeResp(body([], code="05", msg="TIMEOUT").encode())
            return FakeResp(body([item()]).encode())
        got, total = rtms.fetch_page(KEY, "11110", "202610", opener=op, sleep=lambda s: None)
        self.assertEqual((len(got), total, n["i"]), (1, 1, 3))

    def test_summaries(self):
        seen = []
        items = [item(dealAmount="100,000", excluUseAr="84.99"), item(dealAmount="120,000", excluUseAr="84.95", dealDay="20"),
                 item(dealAmount="50,000", excluUseAr="59.9", aptNm="다라"),
                 item(dealAmount="999,999", excluUseAr="84.99", cdealType="O", cdealDay="26.10.30")]
        op = opener_for({("11110", "202610", 1): body(items)}, seen)
        rows, info = rtms.collect(KEY, ["11110"], ["202610"], opener=op)
        self.assertEqual((len(rows), info["cancelledExcluded"], info["reported"], info["received"], info["mismatches"]),
                         (3, 1, 4, 4, []))
        m = rtms.summarize_monthly(rows, info["cancelledByMonth"])
        self.assertEqual((len(m), m[0]["cancelledDeals"]), (1, 1))
        self.assertEqual((m[0]["deals"], m[0]["medianPriceManwon"], m[0]["meanPriceManwon"],
                          m[0]["minPriceManwon"], m[0]["maxPriceManwon"]), (3, 100000, 90000.0, 50000, 120000))
        c = rtms.summarize_complex(rows)
        self.assertEqual([(x["apartment"], x["areaM2Rounded"], x["deals"]) for x in c], [("가나아파트", 85, 2), ("다라", 60, 1)])
        self.assertEqual((c[0]["medianPriceManwon"], c[0]["latestDealDate"], c[0]["latestPriceManwon"]),
                         (110000.0, "2026-10-20", 120000))
        # 해제 거래를 포함해 받아도 요약에서는 빠지고 건수만 따로 센다
        rows2, _ = rtms.collect(KEY, ["11110"], ["202610"], include_cancelled=True, opener=op)
        m2 = rtms.summarize_monthly(rows2)[0]
        self.assertEqual((len(rows2), m2["deals"], m2["cancelledDeals"], m2["maxPriceManwon"]), (4, 3, 1, 120000))
        rows3, info3 = rtms.collect(KEY, ["11110"], ["202610"], max_items=2, opener=op)
        self.assertEqual((len(rows3), info3["stoppedBy"]), (2, "maxItems"))


if __name__ == "__main__":
    unittest.main()
