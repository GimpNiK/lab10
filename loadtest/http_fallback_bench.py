import argparse
import asyncio
import json
import statistics
import time

import httpx


async def run(url: str, requests: int, concurrency: int, timeout_s: float):
    latencies = []
    ok = 0

    sem = asyncio.Semaphore(concurrency)

    async with httpx.AsyncClient(timeout=timeout_s) as client:
        start = time.perf_counter()

        async def one():
            nonlocal ok
            async with sem:
                t0 = time.perf_counter()
                try:
                    r = await client.get(url)
                    r.raise_for_status()
                    ok += 1
                except Exception:
                    return
                t1 = time.perf_counter()
                latencies.append((t1 - t0) * 1000.0)  # ms

        tasks = [asyncio.create_task(one()) for _ in range(requests)]
        await asyncio.gather(*tasks)
        elapsed_s = time.perf_counter() - start

    if not latencies:
        return {
            "url": url,
            "requests": requests,
            "concurrency": concurrency,
            "ok": ok,
            "elapsed_s": elapsed_s,
            "latencies_ms": [],
        }

    latencies_sorted = sorted(latencies)
    p = lambda q: latencies_sorted[int(round(q * (len(latencies_sorted) - 1)))]

    return {
        "url": url,
        "requests": requests,
        "concurrency": concurrency,
        "ok": ok,
        "elapsed_s": elapsed_s,
        "rps": ok / elapsed_s if elapsed_s > 0 else None,
        "avg_ms": statistics.mean(latencies),
        "p50_ms": p(0.50),
        "p95_ms": p(0.95),
        "p99_ms": p(0.99),
        "max_ms": max(latencies),
        "min_ms": min(latencies),
    }


def main():
    ap = argparse.ArgumentParser(description="Simple HTTP load test fallback (no wrk/ab).")
    ap.add_argument("--url", required=True)
    ap.add_argument("--requests", type=int, default=20000)
    ap.add_argument("--concurrency", type=int, default=200)
    ap.add_argument("--timeout", type=float, default=5.0)
    ap.add_argument("--out", required=True, help="Output JSON file")
    args = ap.parse_args()

    result = asyncio.run(run(args.url, args.requests, args.concurrency, args.timeout))
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(args.out)


if __name__ == "__main__":
    main()

