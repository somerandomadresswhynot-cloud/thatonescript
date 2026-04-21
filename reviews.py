# -*- coding: utf-8 -*-
"""
Asynchronous Wildberries downloader – **reviews/comments by SKU**
==================================================================================
For every SKU in *wb_reviews_ids.txt* the script performs one request:

GET https://mpstats.io/api/analytics/v1/wb/items/{SKU}/comments
→ JSON: {"last_request": <epoch>, "comments": [{date, valuation, text, answer}, ...]}

Raw response per SKU:
    {BASE_PATH}/data/wb/comments/raw/WB-comments-{SKU}-{stamp}.json
Summary CSV:
    {BASE_PATH}/reports/wb_comments_summary-YYYYMMDD_HHMMSS.csv
"""

from __future__ import annotations

import asyncio
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Dict, Any, Optional

import pandas as pd
from tqdm import tqdm

from api import make_api_request  # your helper that attaches headers/auth
from endpoints import endpoints

###############################################################################
# Configuration
###############################################################################

BASE_PATH   = Path(r"D:\Desktop\Проекты\in progress\2025-10-07 - отзывы для Гал")
SKU_FILE    = "wb_reviews_ids.txt"          # one WB SKU per line ("#" starts a comment)
RAW_DIR     = BASE_PATH / "data/wb/comments/raw"
REPORT_DIR  = BASE_PATH / "reports"
RAW_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

# Concurrency & retry
MAX_CONCURRENCY     = 40
RATE_LIMIT_PER_SEC  = 2
RETRIES             = 3
BACKOFF_BASE_SEC    = 1.0

# Endpoint
EP_COMMENTS = endpoints["wb"]["item"]["comments"]

# Thread pool for blocking requests
_executor = ThreadPoolExecutor(max_workers=MAX_CONCURRENCY)

###############################################################################
# Helpers
###############################################################################

def load_skus(path: str) -> List[str]:
    """Return a cleaned list of SKUs, ignoring blank lines and comments."""
    with open(path, "r", encoding="utf-8") as fh:
        return [ln.split("#", 1)[0].strip() for ln in fh
                if ln.strip() and not ln.lstrip().startswith("#")]

class RateLimiter:
    """Simple async token-bucket limiter (N calls / second)."""
    def __init__(self, max_calls: int, period: float = 1.0):
        loop = asyncio.get_event_loop()
        self.max_calls = max_calls
        self.period = period
        self.tokens = max_calls
        self.reset = loop.time()
        self._lock = asyncio.Lock()

    async def acquire(self):
        while True:
            async with self._lock:
                now = asyncio.get_event_loop().time()
                if now - self.reset >= self.period:
                    self.tokens, self.reset = self.max_calls, now
                if self.tokens > 0:
                    self.tokens -= 1
                    return
            await asyncio.sleep(0.01)

def _save_json(path: Path, data: Any):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)

def _request_sync(method: str, url: str, params: Dict[str, Any] | None = None):
    """Thin wrapper around *make_api_request* suitable for *run_in_executor*."""
    return make_api_request(method, url, params=params)

def _safe_epoch(val: Optional[int]) -> int:
    """Return an epoch seconds stamp: prefer *val* if truthy, else now() UTC."""
    if isinstance(val, (int, float)) and val > 0:
        return int(val)
    return int(datetime.now(timezone.utc).timestamp())

###############################################################################
# Core async per-SKU routine
###############################################################################

async def _fetch_one(sku: str, limiter: RateLimiter) -> Dict[str, Any]:
    """Download the comments (reviews) JSON for *sku* and write it to disk."""
    loop = asyncio.get_running_loop()
    url = EP_COMMENTS["url"].format(id=sku)

    for attempt in range(RETRIES):
        try:
            await limiter.acquire()
            data = await loop.run_in_executor(
                _executor, _request_sync, EP_COMMENTS["method"], url, None
            )

            if not data or not isinstance(data, dict):
                raise RuntimeError("empty_or_invalid_json")

            comments = data.get("comments") or []
            stamp = _safe_epoch(data.get("last_request"))
            dest_file = RAW_DIR / f"WB-comments-{sku}-{stamp}.json"

            # If exact same target exists, skip download but still compute summary
            if dest_file.exists():
                n = len(comments)
                first_date = min((c.get("date") for c in comments if c.get("date")), default="")
                last_date  = max((c.get("date") for c in comments if c.get("date")), default="")
                return {
                    "sku": sku, "n_comments": n,
                    "first_date": first_date, "last_date": last_date,
                    "status": "skipped_exists", "json_path": str(dest_file)
                }

            _save_json(dest_file, data)

            n = len(comments)
            first_date = min((c.get("date") for c in comments if c.get("date")), default="")
            last_date  = max((c.get("date") for c in comments if c.get("date")), default="")

            return {
                "sku": sku, "n_comments": n,
                "first_date": first_date, "last_date": last_date,
                "status": "success", "json_path": str(dest_file)
            }

        except Exception as exc:
            if attempt == RETRIES - 1:
                return {
                    "sku": sku, "n_comments": 0,
                    "first_date": "", "last_date": "",
                    "status": f"failure:{exc}", "json_path": ""
                }
            await asyncio.sleep(BACKOFF_BASE_SEC * (2 ** attempt))

###############################################################################
# Orchestrator
###############################################################################

async def main_async():
    skus = load_skus(SKU_FILE)
    if not skus:
        print("SKU list empty – nothing to do.")
        return

    limiter = RateLimiter(RATE_LIMIT_PER_SEC)
    tasks   = [asyncio.create_task(_fetch_one(s, limiter)) for s in skus]

    results: List[Dict[str, Any]] = []
    for coro in tqdm(asyncio.as_completed(tasks), total=len(tasks), desc="Downloading"):
        results.append(await coro)

    df = pd.DataFrame(results, columns=["sku","n_comments","first_date","last_date","status","json_path"])
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    csv_path = REPORT_DIR / f"wb_comments_summary-{ts}.csv"
    df.to_csv(csv_path, index=False, encoding="utf-8-sig")

    ok   = int((df["status"] == "success").sum())
    skip = int((df["status"] == "skipped_exists").sum())
    fail = int(len(df) - ok - skip)
    print(f"\nDone. Success: {ok}  Skipped(existing): {skip}  Failed: {fail}")
    print(f"Summary → {csv_path}")

###############################################################################
# Entry-point
###############################################################################

def main():
    asyncio.run(main_async())

if __name__ == "__main__":
    main()
