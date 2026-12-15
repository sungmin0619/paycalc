"""Apify Actor 진입점. 입력을 읽어 실거래가를 받고, 데이터셋과 요약을 저장한다."""
import asyncio
import datetime
import os

from apify import Actor

from . import rtms

KST = datetime.timezone(datetime.timedelta(hours=9))


async def main() -> None:
    async with Actor:
        inp = await Actor.get_input() or {}
        key = (inp.get("serviceKey") or "").strip()
        if not key:
            await Actor.fail(status_message="serviceKey is required: paste your own free data.go.kr key.")
            return
        this_month = datetime.datetime.now(KST).strftime("%Y%m")
        start = str(inp.get("startMonth") or this_month).strip()
        end = str(inp.get("endMonth") or start).strip()
        codes = [str(c).strip() for c in (inp.get("districtCodes") or []) if str(c).strip()]
        mode = inp.get("outputMode") or "transactions"
        try:
            months = rtms.month_range(start, end)
            if not codes:
                raise ValueError("districtCodes에 지역코드를 하나 이상 넣어야 합니다.")
            rows, info = await asyncio.to_thread(
                rtms.collect, key, codes, months,
                include_cancelled=bool(inp.get("includeCancelled")),
                max_items=int(inp.get("maxItems") or 0) or None,
                delay=max(0, int(200 if inp.get("requestDelayMs") is None else inp["requestDelayMs"])) / 1000,
                log=Actor.log.info,
                base_url=os.environ.get("RTMS_BASE_URL") or rtms.BASE_URL,
            )
        except (ValueError, rtms.ApiError) as e:
            await Actor.fail(status_message=rtms.scrub(str(e), key))
            return

        monthly = rtms.summarize_monthly(rows, info["cancelledByMonth"])
        by_complex = rtms.summarize_complex(rows)
        out = {"transactions": rows, "monthlySummary": monthly, "complexSummary": by_complex}.get(mode, rows)
        if out:
            await Actor.push_data(out)
        await Actor.set_value("SUMMARY", {"run": info, "monthly": monthly, "byComplex": by_complex,
                                           "source": rtms.SOURCE})
        note = {"dailyLimit": " (stopped: daily API limit)", "maxItems": " (stopped: maxItems)"}.get(info["stoppedBy"], "")
        await Actor.set_status_message(f"{len(out)} rows, {info['apiCalls']} API calls{note}")
