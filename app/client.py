import asyncio
import time

import aiohttp


async def fetch_url(session, url, timeout_sec):
    start = time.perf_counter()

    try:
        timeout = aiohttp.ClientTimeout(total=timeout_sec)
        async with session.get(url, timeout=timeout) as response:
            elapsed_ms = int((time.perf_counter() - start) * 1000)

            try:
                data = await response.json()
            except Exception:
                data = await response.text()

            if 200 <= response.status < 300:
                return {
                    "url": url,
                    "status": response.status,
                    "data": data,
                    "elapsed_ms": elapsed_ms,
                }

            return {
                "url": url,
                "status": response.status,
                "error": str(data),
                "elapsed_ms": elapsed_ms,
            }

    except asyncio.TimeoutError:
        return {
            "url": url,
            "timeout": True,
            "elapsed_ms": int(timeout_sec * 1000),
        }

    except Exception as error:
        elapsed_ms = int((time.perf_counter() - start) * 1000)
        return {
            "url": url,
            "error": str(error),
            "elapsed_ms": elapsed_ms,
        }
