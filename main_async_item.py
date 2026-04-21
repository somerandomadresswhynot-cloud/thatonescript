# -*- coding: utf-8 -*-
"""
Asynchronous Wildberries downloader – **latest Full‑Page by SKU**
=================================================================
For every SKU in *wb_skus.txt* the script performs **two** requests:

1. **Versions list** – `GET /wb/get/item/{SKU}/full_page/versions`  → returns a
   JSON array of `{date, version}` objects.
2. Pick the newest entry (`max(date)`), then **GET**
   `…/full_page?version=<hash>` to obtain the full‑page snapshot.

Each snapshot is saved as:
```
{BASE_PATH}/data/wb/full_page/raw/WB-full_page-{SKU}-{version}.json
```
A CSV summary (SKU, version, status) is written to `reports/`.

❗ **No** date, group‑by or other parameters are required.
"""

from __future__ import annotations

import asyncio
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any

import pandas as pd
from tqdm import tqdm

from api import make_api_request
from endpoints import endpoints

###############################################################################
# Configuration
###############################################################################

BASE_PATH   = Path(r"D:\Desktop\Проекты\in progress\2025-05-18 - Олеся Сабитова, зимние шапочки")
SKU_FILE    = "wb_skus.txt"                 # one SKU per line ("#" starts a comment)
RAW_DIR     = BASE_PATH / "data/wb/full_page/raw"
REPORT_DIR  = BASE_PATH / "reports"
RAW_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

# Concurrency & retry
MAX_CONCURRENCY     = 40
RATE_LIMIT_PER_SEC  = 8
RETRIES             = 3
BACKOFF_BASE_SEC    = 1.0

# Thread pool for blocking requests
_executor = ThreadPoolExecutor(max_workers=MAX_CONCURRENCY)

###############################################################################
# Endpoint templates
###############################################################################

EP_FULL      = endpoints["wb"]["item"]["full_page"]          # …/full_page?version=
EP_VERSIONS  = endpoints["wb"]["item"]["full_page_versions"]  # …/full_page/versions

###############################################################################
# Helpers
###############################################################################

def load_skus(path: str) -> List[str]:
    """Return a cleaned list of SKUs, ignoring blank lines and comments."""
    with open(path, "r", encoding="utf-8") as fh:
        return [ln.split("#", 1)[0].strip() for ln in fh
                if ln.strip() and not ln.lstrip().startswith("#")]

class RateLimiter:
    """Simple async token‑bucket limiter (N calls / second)."""
    def __init__(self, max_calls: int, period: float = 1.0):
        self.max_calls = max_calls; self.period = period
        self.tokens = max_calls; self.reset = asyncio.get_event_loop().time()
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

###############################################################################
# Blocking wrappers (executed in thread pool)
###############################################################################

def _save_json(path: Path, data: Any):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)

def _request_sync(method: str, url: str, params: Dict[str, Any] | None = None):
    """Thin wrapper around *make_api_request* suitable for *run_in_executor*."""
    return make_api_request(method, url, params=params)

###############################################################################
# Core async per‑SKU routine
###############################################################################

async def _fetch_one(sku: str, limiter: RateLimiter) -> Dict[str, str]:
    """Download the newest full‑page snapshot for *sku*."""
    loop = asyncio.get_running_loop()

    # ---- 1. get versions list -------------------------------------------------
    await limiter.acquire()
    versions_url  = EP_VERSIONS["url"].format(sku=sku)
    versions_data = await loop.run_in_executor(
        _executor, _request_sync, EP_VERSIONS["method"], versions_url, None
    )

    if not versions_data or not isinstance(versions_data, list):
        return {"sku": sku, "status": "failure:versions"}

    latest = max(versions_data, key=lambda d: d.get("date", 0))
    version_hash = latest.get("version")
    if not version_hash:
        return {"sku": sku, "status": "failure:no_version"}

    dest_file = RAW_DIR / f"WB-full_page-{sku}-{version_hash}.json"
    if dest_file.exists():
        return {"sku": sku, "version": version_hash, "status": "skipped_exists"}

    # ---- 2. get full_page for that version ------------------------------------
    full_url = EP_FULL["url"].format(sku=sku)

    for attempt in range(RETRIES):
        try:
            await limiter.acquire()
            data = await loop.run_in_executor(
                _executor, _request_sync, EP_FULL["method"], full_url, {"version": version_hash}
            )
            if not data:
                raise RuntimeError("empty json")
            _save_json(dest_file, data)
            return {"sku": sku, "version": version_hash, "status": "success"}
        except Exception as exc:
            if attempt == RETRIES - 1:
                return {"sku": sku, "version": version_hash, "status": f"failure:{exc}"}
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

    results: List[Dict[str, str]] = []
    for coro in tqdm(asyncio.as_completed(tasks), total=len(tasks), desc="Downloading"):
        results.append(await coro)

    df = pd.DataFrame(results)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    csv_path = REPORT_DIR / f"full_page_summary-{ts}.csv"
    df.to_csv(csv_path, index=False, encoding="utf-8-sig")

    ok   = (df["status"] == "success").sum()
    skip = (df["status"] == "skipped_exists").sum()
    fail = len(df) - ok - skip
    print(f"\nDone. Success: {ok}  Skipped(existing): {skip}  Failed: {fail}")
    print(f"Summary → {csv_path}")

###############################################################################
# Entry‑point
###############################################################################

def main():
    asyncio.run(main_async())

if __name__ == "__main__":
    main()
