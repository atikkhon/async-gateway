import asyncio
import time
import uuid

import aiohttp

from app.client import fetch_url


def is_success(result):
    return "status" in result and 200 <= result["status"] < 300


async def _limited_fetch(session, url, timeout_sec, semaphore):
    async with semaphore:
        return await fetch_url(session, url, timeout_sec)


async def aggregate_data(request, adaptive_stats):
    start = time.perf_counter()
    urls = request.urls
    strategy = request.strategy
    max_concurrent = request.max_concurrent
    timeout_sec = request.timeout_sec
    concurrent_used = max_concurrent

    async with aiohttp.ClientSession() as session:
        if strategy == "timeout_race":
            concurrent_used = len(urls)
            tasks = [fetch_url(session, url, timeout_sec) for url in urls]
            results = await asyncio.gather(*tasks)

        elif strategy == "adaptive":
            limits = [adaptive_stats.get_limit(url, max_concurrent) for url in urls]
            concurrent_used = min(max_concurrent, min(limits))
            semaphore = asyncio.Semaphore(concurrent_used)
            tasks = [_limited_fetch(session, url, timeout_sec, semaphore) for url in urls]
            results = await asyncio.gather(*tasks)

        else:
            strategy = "fixed"
            semaphore = asyncio.Semaphore(max_concurrent)
            tasks = [_limited_fetch(session, url, timeout_sec, semaphore) for url in urls]
            results = await asyncio.gather(*tasks)

    for result in results:
        success = is_success(result)
        adaptive_stats.record(result["url"], success, result["elapsed_ms"])
        if strategy == "adaptive":
            adaptive_stats.adjust(result["url"], max_concurrent)

    total_time_ms = int((time.perf_counter() - start) * 1000)
    successful = sum(1 for result in results if is_success(result))
    failed = len(results) - successful

    response = {
        "request_id": str(uuid.uuid4()),
        "results": results,
        "summary": {
            "total": len(results),
            "successful": successful,
            "failed": failed,
            "total_time_ms": total_time_ms,
            "strategy_used": strategy,
            "concurrent_used": concurrent_used,
        },
    }

    if strategy == "adaptive":
        response["adaptive_stats"] = adaptive_stats.export(urls, max_concurrent)

    return response
