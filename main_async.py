# -*- coding: utf-8 -*-
"""
Unified **asynchronous** marketplace data fetcher that creates the same compact
pivot‑style report as the original synchronous version, but executes all API
requests concurrently, honours a per‑second rate‑limit, and retries each
request up to three times with exponential back‑off.


"""

from __future__ import annotations

import os
import re
import asyncio
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Tuple

import pandas as pd
from tqdm import tqdm

from api import construct_filename, fetch_data
from endpoints import endpoints

###############################################################################
# Helper functions & Async primitives
###############################################################################

def load_categories_from_file(file_path: str) -> List[str]:
    """Read lines from *file_path* stripping empty/blank ones."""
    with open(file_path, 'r', encoding='utf-8') as file:
        return [line.strip() for line in file if line.strip()]

def _sanitize_filename(part: str) -> str:
    """Return *part* converted to a safe filename stub (lower‑kebab, ascii)."""
    part = part.replace("/", "-").replace("\\", "-")
    part = re.sub(r"[^0-9A-Za-z\-_.]+", "-", part)
    return part.strip("-_.").lower() or "_"

def build_expected_file_path(output_dir: Path,
                             category: str,
                             fbs_val: int,
                             start_row: int,
                             end_row: int,
                             granularity: str,
                             file_ext: str = "csv") -> Path:
    """Recreate the path that *fetch_data* will emit for (category, fbs_val).

    NOTE → This is only a *best‑effort* guess. If it misses a corner case the
    downstream `fetch_data` still has `check_existing_files=True`, so it will
    detect the file and skip the network call anyway – preventing duplicates.
    """
    stub = _sanitize_filename(category)
    return output_dir / f"{stub}__fbs{fbs_val}__{granularity}_{start_row}-{end_row}.{file_ext}"

class RateLimiter:
    """Simple in‑memory async rate limiter (token bucket, 1‑second window)."""

    def __init__(self, max_calls: int, period: float = 1.0):
        self._max_calls = max_calls
        self._period = period
        self._calls = 0
        self._reset = asyncio.get_event_loop().time()
        self._lock = asyncio.Lock()

    async def acquire(self) -> None:
        while True:
            async with self._lock:
                now = asyncio.get_event_loop().time()
                if now - self._reset >= self._period:
                    self._reset = now
                    self._calls = 0
                if self._calls < self._max_calls:
                    self._calls += 1
                    return
            await asyncio.sleep(0.01)

###############################################################################
# Global configuration & constants
###############################################################################

BASE_PATH = Path(r'C:\Users\redmi\Desktop\Задачи ArtVils\2026-04-21 -- Первые выгрузки из MPStats')

ozon_categories_file = 'ozon_categories.txt'
wb_categories_file   = 'wb_categories.txt'
ym_categories_file   = 'ym_categories.txt'

ozon_categories = load_categories_from_file(ozon_categories_file)
wb_categories   = load_categories_from_file(wb_categories_file)
ym_categories   = load_categories_from_file(ym_categories_file)

start_date_common = '2022-01-01'
end_date_common   = '2026-04-20'

sort_by = {'sortModel': [{'colId': 'revenue', 'sort': 'desc'}]}
filter_model = {"revenue":{"filterType":"number","type":"greaterThan","filter":100000}}
group_by = 'month'

fbs_values = [0,1]

# <- back to **True** so fetch_data can still bail out on files our pre‑scan
# might miss (e.g., per‑year splits).
check_existing_files = True

REQUEST_LIMITS = {'wb': 6000, 'oz': 999_999, 'ym': 600}

# Directory structure (forward‑slash paths to avoid JSON‑escape hassle)
wb_dirs = {
    'Module 1': BASE_PATH / 'data/wb/sellers/raw',
    'Module 2': BASE_PATH / 'data/wb/by_date/raw',
    'Module 3': BASE_PATH / 'data/wb/price_segmentation/raw',
    'Module 4': BASE_PATH / 'data/wb/sku/raw',
    'Module 5': BASE_PATH / 'data/wb/sellers_2/raw',
    'Module 6': BASE_PATH / 'data/wb/brand_categories/raw'
}
oz_dirs = {
    'Module 1': BASE_PATH / 'data/ozon/sellers/raw',
    'Module 2': BASE_PATH / 'data/ozon/by_date/raw',
    'Module 3': BASE_PATH / 'data/ozon/price_segmentation/raw',
    'Module 4': BASE_PATH / 'data/ozon/sku/raw',
    'Module 5': BASE_PATH / 'data/ozon/sellers_2/raw',
    'Module 6': BASE_PATH / 'data/ozon/brand_categories/raw'
}
ym_dirs = {
    'Module 1': BASE_PATH / 'data/ym/sellers/raw',
    'Module 2': BASE_PATH / 'data/ym/by_date/raw',
    'Module 3': BASE_PATH / 'data/ym/price_segmentation/raw',
    'Module 4': BASE_PATH / 'data/ym/sku/raw',
    'Module 5': BASE_PATH / 'data/ym/sellers_2/raw',
    'Module 6': BASE_PATH / 'data/ym/brand_categories/raw'
}
price_segmentation_params: Dict[str, Any] = {}

MAX_CONCURRENCY = 8
RATE_LIMIT_PER_SEC = 2
RETRIES = 12

_executor = ThreadPoolExecutor(max_workers=MAX_CONCURRENCY)

async def run_fetch_data_async(*args, **kwargs):
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(_executor, partial(fetch_data, *args, **kwargs))

async def fetch_with_retry(rate_limiter: RateLimiter,
                           retries: int,
                           backoff_base: float,
                           *args, **kwargs) -> None:
    for attempt in range(retries):
        try:
            await rate_limiter.acquire()
            await run_fetch_data_async(*args, **kwargs)
            return
        except Exception:
            if attempt == retries - 1:
                raise
            await asyncio.sleep(backoff_base * (2 ** attempt))

###############################################################################
# Module configuration per marketplace (unchanged)
###############################################################################

def build_configs(marketplace: str, dirs: Dict[str, Path]) -> List[Dict[str, Any]]:
    base_cfg = {
        'start_date' : start_date_common,
        'end_date'   : end_date_common,
        'request_limit' : REQUEST_LIMITS[marketplace],
        'sort_by'    : sort_by,
        'filter_model' : filter_model,
        'check_existing_files': check_existing_files,
        'paginate': True,
        'page_size': 2000,
        'intra_request_delay': 0.15,
        # NEW: default to 0-based indexing (works per your observation)
        'row_base': 0
    }

    # --- Wildberries modules --------------------------------------------------
    if marketplace == 'wb':
        return [
            {**base_cfg, 'name': 'Module 1', 'run': False,
             'endpoint': endpoints['wb']['category']['brands'],
             'granularity': 'year', 'start_row': 1, 'end_row': 10_000,
             'output_dir': dirs['Module 1'], 'extra_kwargs': {}},
            {**base_cfg, 'name': 'Module 2', 'run': False,
             'endpoint': endpoints['wb']['category']['by_date'],
             'granularity': 'year', 'start_row': 1, 'end_row': 10_000,
             'output_dir': dirs['Module 2'], 'extra_kwargs': {'group_by': group_by}},
            {**base_cfg, 'name': 'Module 3', 'run': False,
             'endpoint': endpoints['wb']['category']['price_segmentation'],
             'granularity': 'year', 'start_row': 1, 'end_row': 10_000,
             'output_dir': dirs['Module 3'], 'extra_kwargs': price_segmentation_params},
            {**base_cfg, 'name': 'Module 4', 'run': True,
             'endpoint': endpoints['wb']['category']['general'],
             'granularity': 'sum', 'start_row': 0,
             'output_dir': dirs['Module 4'], 'extra_kwargs': {}},
            {**base_cfg, 'name': 'Module 5', 'run': False,
             'endpoint': endpoints['wb']['category']['sellers'],  # same as module 1
             'granularity': 'month', 'start_row': 0, 'end_row': 10_000,
             'output_dir': dirs['Module 5'], 'extra_kwargs': {}},
            {**base_cfg, 'name': 'Module 6', 'run': False,
             'endpoint': endpoints['wb']['category']['brands'],
             'granularity': 'month', 'start_row': 1, 'end_row': 10_000,
             'output_dir': dirs['Module 6'], 'extra_kwargs': {}}
        ]

    # --- Ozon modules ---------------------------------------------------------
    if marketplace == 'oz':
        return [
            {**base_cfg, 'name': 'Module 1', 'run': False,
             'endpoint': endpoints['oz']['category']['brands'],
             'granularity': 'year', 'start_row': 1, 'end_row': 20_000,
             'output_dir': dirs['Module 1'], 'extra_kwargs': {}},
            {**base_cfg, 'name': 'Module 2', 'run': False,
             'endpoint': endpoints['oz']['category']['by_date'],
             'granularity': 'year', 'start_row': 1, 'end_row': 20_000,
             'output_dir': dirs['Module 2'], 'extra_kwargs': {'group_by': group_by}},
            {**base_cfg, 'name': 'Module 3', 'run': False,
             'endpoint': endpoints['oz']['category']['price_segmentation'],
             'granularity': 'year', 'start_row': 1, 'end_row': 20_000,
             'output_dir': dirs['Module 3'], 'extra_kwargs': price_segmentation_params},
            {**base_cfg, 'name': 'Module 4', 'run': True,
             'endpoint': endpoints['oz']['category']['general'],
             'granularity': 'month', 'start_row': 0,
             'output_dir': dirs['Module 4'], 'extra_kwargs': {}},
            {**base_cfg, 'name': 'Module 5', 'run': False,
             'endpoint': endpoints['oz']['category']['sellers'],  # alt.
             'granularity': 'month', 'start_row': 1, 'end_row': 20_000,
             'output_dir': dirs['Module 5'], 'extra_kwargs': {}},
            {**base_cfg, 'name': 'Module 6', 'run': False,
             'endpoint': endpoints['oz']['category']['brands'],
             'granularity': 'month', 'start_row': 1, 'end_row': 20_000,
             'output_dir': dirs['Module 6'], 'extra_kwargs': {}}
        ]

    # --- Yandex Market modules -----------------------------------------------
    return [
        {**base_cfg, 'name': 'Module 1', 'run': False,
         'endpoint': endpoints['ym']['category']['brands'],
         'granularity': 'year', 'start_row': 1, 'end_row': 20_000,
         'output_dir': dirs['Module 1'], 'extra_kwargs': {}},
        {**base_cfg, 'name': 'Module 2', 'run': False,
         'endpoint': endpoints['ym']['category']['by_date'],
         'granularity': 'year', 'start_row': 1, 'end_row': 20_000,
         'output_dir': dirs['Module 2'], 'extra_kwargs': {'group_by': group_by}},
        {**base_cfg, 'name': 'Module 3', 'run': False,
         'endpoint': endpoints['ym']['category']['price_segmentation'],
         'granularity': 'year', 'start_row': 1, 'end_row': 20_000,
         'output_dir': dirs['Module 3'], 'extra_kwargs': price_segmentation_params},
        {**base_cfg, 'name': 'Module 4', 'run': False,
         'endpoint': endpoints['ym']['category']['general'],
         'granularity': 'year', 'start_row': 1,
         'output_dir': dirs['Module 4'], 'extra_kwargs': {}},
        {**base_cfg, 'name': 'Module 5', 'run': False,
         'endpoint': endpoints['ym']['category']['sellers'],
         'granularity': 'year', 'start_row': 1, 'end_row': 20_000,
         'output_dir': dirs['Module 5'], 'extra_kwargs': {}},
        {**base_cfg, 'name': 'Module 6', 'run': False,
         'endpoint': endpoints['ym']['category']['brands'],
         'granularity': 'month', 'start_row': 1, 'end_row': 20_000,
         'output_dir': dirs['Module 6'], 'extra_kwargs': {}}
    ]

###############################################################################
# Async processing logic
###############################################################################

async def process_module_async(marketplace: str,
                               categories: List[str],
                               cfg: Dict[str, Any],
                               counters: Dict[str, int],
                               results: List[Dict[str, Any]],
                               fbs_values: List[int],
                               result_lock: asyncio.Lock) -> None:
    if not cfg['run']:
        return  # module disabled

    print(f"\n{marketplace.upper()} {cfg['name']} started…")

    # Pre-scan for existing files
    missing_pairs: List[Tuple[str, int]] = []
    skipped = 0
    endpoint_name = cfg['endpoint']['url'].split('/')[-1]
    for category in categories:
        for fbs_val in fbs_values:
            filename = construct_filename(
                start_date=cfg['start_date'],
                end_date=cfg['end_date'],
                category=category,
                marketplace=marketplace,
                granularity=cfg['granularity'],
                endpoint_name=endpoint_name,
                group_by=cfg.get('group_by'),
                fbs=fbs_val
            )
            file_path = os.path.join(cfg['output_dir'], filename)
            if os.path.exists(file_path):
                skipped += 1
                async with result_lock:
                    results.append({
                        'marketplace': marketplace,
                        'module': cfg['name'],
                        'category': category,
                        'fbs': fbs_val,
                        'status': 'cached'
                    })
            else:
                missing_pairs.append((category, fbs_val))

    if skipped:
        print(f"→ {skipped} files already present; will skip their API calls.")

    if not missing_pairs:
        print(f"→ Nothing to do for {marketplace.upper()} {cfg['name']} — all up‑to‑date.")
        return

    # Concurrency primitives
    semaphore = asyncio.Semaphore(MAX_CONCURRENCY)
    rate_limiter = RateLimiter(RATE_LIMIT_PER_SEC)
    counters_lock = asyncio.Lock()

    async def record_result_async(status: str, category: str, fbs_val: int) -> None:
        async with result_lock:
            results.append({
                'marketplace': marketplace,
                'module': cfg['name'],
                'category': category,
                'fbs': fbs_val,
                'status': status
            })

    async def handle(category: str, fbs_val: int) -> None:
        async with counters_lock:
            if counters['success'] >= cfg['request_limit']:
                return

        async with semaphore:
            status = 'success'
            try:
                await fetch_with_retry(
                    rate_limiter=rate_limiter,
                    retries=RETRIES,
                    backoff_base=1.0,
                    start_date=cfg['start_date'],
                    end_date=cfg['end_date'],
                    marketplace=marketplace,
                    sort_by=cfg['sort_by'],
                    filter_model=cfg['filter_model'],
                    path=category,
                    output_dir=str(cfg['output_dir']),
                    start_row=cfg['start_row'],
                    end_row=cfg.get('end_row', None),  # Safely handle missing 'end_row'
                    endpoint_info=cfg['endpoint'],
                    granularity=cfg['granularity'],
                    check_existing_files=cfg['check_existing_files'],
                    fbs=fbs_val,
                    paginate=cfg.get('paginate', True),
                    page_size=cfg.get('page_size', 5000),
                    intra_request_delay=cfg.get('intra_request_delay', 0.15),
                    row_base=cfg.get('row_base', 0),
                    **cfg.get('extra_kwargs', {})
                )
            except Exception as exc:
                status = 'failure'
                print(f"\nFailed to process {category} in {marketplace.upper()} {cfg['name']} (FBS={fbs_val}): {exc}")
            
            async with counters_lock:
                counters['success' if status == 'success' else 'failure'] += 1

            await record_result_async(status, category, fbs_val)

    tasks = [asyncio.create_task(handle(cat, fbs)) for cat, fbs in missing_pairs]

    for coro in tqdm(asyncio.as_completed(tasks), total=len(tasks),
                     desc=f"{marketplace.upper()} {cfg['name']}"):
        await coro
###############################################################################
# Main orchestration
###############################################################################

async def main_async() -> None:
    results: List[Dict[str, Any]] = []
    result_lock = asyncio.Lock()

    market_to_categories = {
        'wb': wb_categories,
        'oz': ozon_categories,
        'ym': ym_categories,
    }

    market_to_dirs = {
        'wb': wb_dirs,
        'oz': oz_dirs,
        'ym': ym_dirs,
    }

    # Success/failure counters per marketplace
    counters_map = {m: {'success': 0, 'failure': 0} for m in market_to_categories}

    # Sequentially process marketplaces; modules inside each market are also processed sequentially
    # (keeps per‑market counters straightforward).
    for marketplace, categories in market_to_categories.items():
        print(f"\nStarting {marketplace.upper()} data fetching…")
        module_cfgs = build_configs(marketplace, market_to_dirs[marketplace])
        for cfg in module_cfgs:
            await process_module_async(
                marketplace=marketplace,
                categories=categories,
                cfg=cfg,
                counters=counters_map[marketplace],
                results=results,
                fbs_values=fbs_values,
                result_lock=result_lock
            )
        print(f"\n{marketplace.upper()} processing complete. Succeeded: {counters_map[marketplace]['success']}  Failed: {counters_map[marketplace]['failure']}")

    # ---------------------------------------------------------------------
    # Create compact pivot‑style report
    # ---------------------------------------------------------------------
    if not results:
        print('\nNo results captured; nothing to summarise.')
        return

    df = pd.DataFrame(results)
    summary = (df.groupby(['marketplace', 'category', 'module'])['status']
                 .value_counts().unstack(fill_value=0).reset_index())

    report_dir = BASE_PATH / 'reports'
    report_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    report_file = report_dir / f'download_report_{timestamp}.csv'
    summary.to_csv(report_file, index=False, encoding='utf-8')

    print(f"\nDetailed summary report saved to: {report_file.as_posix()}")

###############################################################################
# Entry‑point
###############################################################################

def main() -> None:
    asyncio.run(main_async())

if __name__ == '__main__':
    main()
