# -*- coding: utf-8 -*-
"""
Asynchronous item downloader – latest full item JSON by SKU/ID
==============================================================
Preserves the familiar manual workflow:
- pick MARKET manually at the top
- point SKU_FILE to a plain text list
- run script and get raw JSON files in a familiar full_page/raw folder

For WB:
  GET /items/{id}/full
For Ozon:
  GET /items/{id}/versions -> pick newest hash -> GET /items/{id}/versions/{hash}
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
MARKET      = "wb"                       # "wb" or "oz"
SKU_FILE    = "wb_skus.txt" if MARKET == "wb" else "ozon_skus.txt"
RAW_DIR     = BASE_PATH / f"data/{'wb' if MARKET == 'wb' else 'ozon'}/full_page/raw"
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

EP_FULL      = endpoints[MARKET]["item"]["full"]
EP_VERSIONS  = endpoints[MARKET]["item"].get("versions")
EP_VERSION   = endpoints[MARKET]["item"].get("version")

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
        self.max_calls = max_calls
        self.period = period
        self.tokens = max_calls
        self.reset = asyncio.get_event_loop().time()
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
    return make_api_request(method, url, params=params)

###############################################################################
# Core async per-SKU routine
###############################################################################

async def _fetch_one(item_id: str, limiter: RateLimiter) -> Dict[str, str]:
    loop = asyncio.get_running_loop()

    if MARKET == "oz" and EP_VERSIONS and EP_VERSION:
        await limiter.acquire()
        versions_url = EP_VERSIONS["url"].format(id=item_id)
        versions_data = await loop.run_in_executor(
            _executor, _request_sync, EP_VERSIONS["method"], versions_url, None
        )
        if not versions_data or not isinstance(versions_data, list):
            return {"sku": item_id, "status": "failure:versions"}

        latest = max(versions_data, key=lambda d: d.get("date", ""))
        version_hash = latest.get("hash") or latest.get("version")
        if not version_hash:
            return {"sku": item_id, "status": "failure:no_version"}

        dest_file = RAW_DIR / f"{MARKET.upper()}-full_page-{item_id}-{version_hash}.json"
        if dest_file.exists():
            return {"sku": item_id, "version": version_hash, "status": "skipped_exists"}

        for attempt in range(RETRIES):
            try:
                await limiter.acquire()
                data = await loop.run_in_executor(
                    _executor,
                    _request_sync,
                    EP_VERSION["method"],
                    EP_VERSION["url"].format(id=item_id, hash=version_hash),
                    None,
                )
                if not data:
                    raise RuntimeError("empty json")
                _save_json(dest_file, data)
                return {"sku": item_id, "version": version_hash, "status": "success"}
            except Exception as exc:
                if attempt == RETRIES - 1:
                    return {"sku": item_id, "version": version_hash, "status": f"failure:{exc}"}
                await asyncio.sleep(BACKOFF_BASE_SEC * (2 ** attempt))

    # WB (and fallback) path: /items/{id}/full
    dest_file = RAW_DIR / f"{MARKET.upper()}-full_page-{item_id}.json"
    if dest_file.exists():
        return {"sku": item_id, "status": "skipped_exists"}

    full_url = EP_FULL["url"].format(id=item_id)
    for attempt in range(RETRIES):
        try:
            await limiter.acquire()
            data = await loop.run_in_executor(
                _executor, _request_sync, EP_FULL["method"], full_url, None
            )
            if not data:
                raise RuntimeError("empty json")
            _save_json(dest_file, data)
            return {"sku": item_id, "status": "success"}
        except Exception as exc:
            if attempt == RETRIES - 1:
                return {"sku": item_id, "status": f"failure:{exc}"}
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
    csv_path = REPORT_DIR / f"{MARKET}_full_page_summary-{ts}.csv"
    df.to_csv(csv_path, index=False, encoding="utf-8-sig")

    ok = int((df["status"] == "success").sum())
    skip = int((df["status"] == "skipped_exists").sum())
    fail = len(df) - ok - skip
    print(f"\nDone. Success: {ok}  Skipped(existing): {skip}  Failed: {fail}")
    print(f"Summary → {csv_path}")

###############################################################################
# Entry-point
###############################################################################

def main():
    asyncio.run(main_async())

if __name__ == "__main__":
    main()
