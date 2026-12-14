"""Concurrent, read-only HTTP probe for a deployed IS-MV Django endpoint.

Run after deployment:
  ISMV_LOAD_URL='http://127.0.0.1:8000/documents/?date_from=2026-01-01' \\
    python -m tests.http_load_probe --requests 300 --workers 20

Only GET requests are sent; the script does not modify application data.
"""
from __future__ import annotations
import argparse
import os
import statistics
import time
import urllib.error
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed


def request_once(url: str, timeout: float, auth: str | None):
    headers = {"Accept": "text/html,application/json", "User-Agent": "IS-MV-LR6-Test/1.0"}
    if auth:
        headers["Authorization"] = auth
    started = time.perf_counter()
    req = urllib.request.Request(url, headers=headers, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            response.read()
            return time.perf_counter() - started, response.status, None
    except urllib.error.HTTPError as exc:
        return time.perf_counter() - started, exc.code, f"HTTP {exc.code}"
    except Exception as exc:  # network/timeout errors are part of the report
        return time.perf_counter() - started, None, type(exc).__name__


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default=os.getenv("ISMV_LOAD_URL"), required=False)
    parser.add_argument("--requests", type=int, default=300)
    parser.add_argument("--workers", type=int, default=20)
    parser.add_argument("--timeout", type=float, default=10.0)
    args = parser.parse_args()
    if not args.url:
        parser.error("Укажите --url или переменную ISMV_LOAD_URL")
    if args.requests < 1 or args.workers < 1 or args.timeout <= 0:
        parser.error("Параметры нагрузки должны быть положительными")

    auth = os.getenv("ISMV_LOAD_AUTHORIZATION")
    started = time.perf_counter()
    results = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(request_once, args.url, args.timeout, auth) for _ in range(args.requests)]
        for future in as_completed(futures):
            results.append(future.result())
    total = time.perf_counter() - started
    durations = [item[0] for item in results]
    status_counts = Counter(str(item[1]) if item[1] is not None else "network_error" for item in results)
    good = sum(1 for _, status, _ in results if status is not None and 200 <= status < 400)
    print(f"URL: {args.url}")
    print(f"Requests: {len(results)}; workers: {args.workers}; success: {good}; failed: {len(results)-good}")
    print(f"Wall time: {total:.3f}s; throughput: {len(results)/total:.2f} req/s")
    print(f"Latency p50: {statistics.median(durations):.4f}s; max: {max(durations):.4f}s")
    print(f"Status codes: {dict(status_counts)}")
    return 0 if good == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
