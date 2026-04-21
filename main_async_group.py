# -*- coding: utf-8 -*-
"""
Может выдавать некорректные данные. Для групп рекомендуется выгружать вручную из интерфейса.

"""
from __future__ import annotations

import asyncio
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from functools import partial
from pathlib import Path
from typing import Dict, Any, List, Tuple

import pandas as pd
from tqdm import tqdm

from api import make_api_request, log_message, generate_date_ranges  # existing helpers
from endpoints import endpoints

###############################################################################
# Configuration
###############################################################################

# ── Paths ────────────────────────────────────────────────────────────────────
BASE_PATH = Path(r"D:\Desktop\Проекты\in progress\2025-10-06 - химия для бассейна")

WB_CATEGORIES_FILE   = "wb_groups.txt"
OZON_CATEGORIES_FILE = "ozon_groups.txt"

WB_OUTPUT_DIR   = BASE_PATH / "dataTEST" / "wb"   / "groups" / "raw"
OZ_OUTPUT_DIR   = BASE_PATH / "dataTEST" / "ozon" / "groups" / "raw"
for _dir in (WB_OUTPUT_DIR, OZ_OUTPUT_DIR):
    _dir.mkdir(parents=True, exist_ok=True)

REPORT_DIR = BASE_PATH / "reports"
REPORT_DIR.mkdir(parents=True, exist_ok=True)

# ── Date range & granularity ────────────────────────────────────────────────
START_DATE  = "2025-01-01"
END_DATE    = "2025-09-30"
GRANULARITY = "sum"          # generate_date_ranges supports many values but we only care about months

# ── Concurrency / rate‑limit ────────────────────────────────────────────────
MAX_CONCURRENCY    = 2
RATE_LIMIT_PER_SEC = 1
RETRIES            = 4

###############################################################################
# Utility helpers
###############################################################################

def _load_categories(file_path: str) -> List[str]:
    """Return non‑empty, stripped lines from *file_path*."""
    with open(file_path, "r", encoding="utf-8") as fh:
        return [ln.strip() for ln in fh if ln.strip()]

class RateLimiter:
    """Very small token‑bucket limiter (N calls per 1‑second window)."""

    def __init__(self, max_calls: int, period: float = 1.0):
        self._max_calls = max_calls
        self._period    = period
        self._reset_ts  = asyncio.get_event_loop().time()
        self._calls     = 0
        self._lock      = asyncio.Lock()

    async def acquire(self) -> None:
        while True:
            async with self._lock:
                now = asyncio.get_event_loop().time()
                if now - self._reset_ts >= self._period:
                    self._reset_ts = now
                    self._calls = 0
                if self._calls < self._max_calls:
                    self._calls += 1
                    return
            await asyncio.sleep(0.01)

###############################################################################
# Thread‑pool wrapper around the blocking HTTP helper
###############################################################################

_executor = ThreadPoolExecutor(max_workers=MAX_CONCURRENCY)

async def _request_sync(method: str, url: str, params: Dict[str, Any], json_body: Dict[str, Any]):
    """Run *make_api_request* in a thread so we don't block the event loop."""
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(
        _executor, partial(make_api_request, method, url, params, json_body)
    )

###############################################################################
# One‑request routine
###############################################################################

async def _fetch_one(mp: str,
                     category: str,
                     d1: str,
                     d2: str,
                     out_dir: Path,
                     limiter: RateLimiter,
                     retries: int = RETRIES) -> str:
    """Download one month for one category & marketplace.

    Returns a status string: "success" | "failure" | "skipped".
    """
    endpoint = endpoints[mp]["groups"]["items"]
    url = endpoint["url"]
    params = {"path": category, "d1": d1, "d2": d2}
    json_body = {"startRow": 0, "endRow": 5000, "filterModel": {}, "sortModel": []}
    file_name = f"{mp}-group-{d1}_{d2}-{category}.json"
    file_path = out_dir / file_name

    if file_path.exists():
        return "skipped"

    for attempt in range(retries):
        try:
            await limiter.acquire()
            data = await _request_sync(endpoint["method"], url, params, json_body)
            if not data:
                raise ValueError("Empty response")
            with file_path.open("w", encoding="utf-8") as fh:
                json.dump(data, fh, ensure_ascii=False, indent=2)
            return "success"
        except Exception as exc:
            if attempt == retries - 1:
                log_message(f"FAILED {mp} {category} {d1}-{d2}: {exc}")
                return "failure"
            await asyncio.sleep(2 ** attempt)  # exponential back‑off

###############################################################################
# Orchestrator
###############################################################################

async def _schedule_market(mp: str,
                           categories: List[str],
                           out_dir: Path,
                           date_ranges: List[Tuple[str, str]],
                           limiter: RateLimiter) -> List[str]:
    tasks = [
        asyncio.create_task(
            _fetch_one(mp, cat, d1, d2, out_dir, limiter)
        )
        for cat in categories
        for d1, d2 in date_ranges
    ]
    statuses: List[str] = []
    for coro in tqdm(asyncio.as_completed(tasks), total=len(tasks), desc=f"Downloading {mp.upper()}"):
        statuses.append(await coro)
    return statuses

async def main_async() -> None:
    # ── Load categories ───────────────────────────────────────────
    wb_categories   = _load_categories(WB_CATEGORIES_FILE)
    ozon_categories = _load_categories(OZON_CATEGORIES_FILE)

    # ── Date windows ──────────────────────────────────────────────
    date_ranges = generate_date_ranges(START_DATE, END_DATE, GRANULARITY)

    # ── Shared rate‑limiter ──────────────────────────────────────
    limiter = RateLimiter(RATE_LIMIT_PER_SEC)

    # ── Launch downloads ─────────────────────────────────────────
    wb_stats, oz_stats = await asyncio.gather(
        _schedule_market("wb",  wb_categories,   WB_OUTPUT_DIR, date_ranges, limiter),
        _schedule_market("oz",  ozon_categories, OZ_OUTPUT_DIR, date_ranges, limiter),
    )

    # ── Summarise ────────────────────────────────────────────────
    all_statuses = wb_stats + oz_stats
    summary = pd.Series(all_statuses).value_counts().to_frame("count").reset_index().rename(columns={"index": "status"})
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_csv = REPORT_DIR / f"groups_download_summary_{ts}.csv"
    summary.to_csv(out_csv, index=False, encoding="utf-8-sig")
    print("\nSummary saved:", out_csv)

###############################################################################
# Entrypoint
###############################################################################

def main() -> None:
    asyncio.run(main_async())

if __name__ == "__main__":
    main()
