#api.py

import os
import json
import re
import time
from urllib.parse import quote
from urllib.parse import quote_plus
import calendar
import requests
from datetime import datetime, timedelta
from dotenv import load_dotenv

load_dotenv()

# Authorization token and headers
TOKEN = os.getenv("API_KEY")  # Replace 'redacted' with your actual token
HEADERS = {
    'X-Mpstats-TOKEN': TOKEN,
    'Content-Type': 'application/json'
}

# Log file
LOG_FILE = 'script_log.txt'

# Log function
def log_message(message):
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    with open(LOG_FILE, 'a', encoding='utf-8') as log_file:
        log_file.write(f'{timestamp} - {message}\n')

def _extract_rows(payload):
    """Return a list of rows from an MPStats-like payload."""
    if payload is None:
        return []
    if isinstance(payload, dict):
        rows = payload.get('data')
        if isinstance(rows, list):
            return rows
    if isinstance(payload, list):
        return payload
    return []

def generate_date_ranges(start_date_str, end_date_str, granularity='sum'):
    """
    Return a list of (d1, d2) tuples between start_date_str and end_date_str inclusive,
    split by the requested granularity.

    Supported granularities:
      - 'sum' (single range)
      - 'day'
      - 'week'       (start_date..that Sunday, then 7‑day blocks; not strictly aligned)
      - 'iso_week'   (aliases: 'iso-week', 'isoweek') — ISO weeks (Mon..Sun), aligned
      - 'month'
      - 'quarter'
      - 'halfyear'
      - 'year'
    """
    start_date = datetime.strptime(start_date_str, '%Y-%m-%d')
    end_date = datetime.strptime(end_date_str, '%Y-%m-%d')
    date_ranges = []

    if granularity == 'sum':
        date_ranges.append((start_date_str, end_date_str))

    elif granularity == 'day':
        current_date = start_date
        while current_date <= end_date:
            d = current_date.strftime('%Y-%m-%d')
            date_ranges.append((d, d))
            current_date += timedelta(days=1)

    elif granularity == 'week':
        # Weeks ending on Sunday; first range starts at start_date (may be partial)
        current_date = start_date
        while current_date <= end_date:
            week_end = current_date + timedelta(days=6 - current_date.weekday())  # Monday=0..Sunday=6
            if week_end > end_date:
                week_end = end_date
            date_ranges.append((current_date.strftime('%Y-%m-%d'), week_end.strftime('%Y-%m-%d')))
            current_date = week_end + timedelta(days=1)

    elif granularity in ('iso_week', 'iso-week', 'isoweek'):
        # ISO weeks are Monday..Sunday, aligned to boundaries.
        # First range is clamped to start_date; final range is clamped to end_date.
        current_date = start_date
        while current_date <= end_date:
            # Start of ISO week (Monday)
            start_of_week = current_date - timedelta(days=current_date.isoweekday() - 1)  # isoweekday: Mon=1..Sun=7
            end_of_week = start_of_week + timedelta(days=6)  # Sunday

            range_start = max(current_date, start_of_week)
            range_end = min(end_of_week, end_date)

            date_ranges.append((range_start.strftime('%Y-%m-%d'), range_end.strftime('%Y-%m-%d')))
            # Jump to the next ISO week
            current_date = end_of_week + timedelta(days=1)

    elif granularity == 'month':
        current_date = start_date
        while current_date <= end_date:
            last_day_of_month = calendar.monthrange(current_date.year, current_date.month)[1]
            month_end = current_date.replace(day=last_day_of_month)
            if month_end > end_date:
                month_end = end_date
            date_ranges.append((current_date.strftime('%Y-%m-%d'), month_end.strftime('%Y-%m-%d')))
            current_date = month_end + timedelta(days=1)

    elif granularity == 'quarter':
        current_date = start_date
        while current_date <= end_date:
            current_quarter = (current_date.month - 1) // 3 + 1
            quarter_end_month = current_quarter * 3
            last_day_of_quarter_month = calendar.monthrange(current_date.year, quarter_end_month)[1]
            quarter_end = datetime(current_date.year, quarter_end_month, last_day_of_quarter_month)
            if quarter_end > end_date:
                quarter_end = end_date
            date_ranges.append((current_date.strftime('%Y-%m-%d'), quarter_end.strftime('%Y-%m-%d')))
            current_date = quarter_end + timedelta(days=1)

    elif granularity == 'halfyear':
        current_date = start_date
        while current_date <= end_date:
            if current_date.month <= 6:
                halfyear_end = datetime(current_date.year, 6, 30)
            else:
                halfyear_end = datetime(current_date.year, 12, 31)
            if halfyear_end > end_date:
                halfyear_end = end_date
            date_ranges.append((current_date.strftime('%Y-%m-%d'), halfyear_end.strftime('%Y-%m-%d')))
            current_date = halfyear_end + timedelta(days=1)

    elif granularity == 'year':
        current_date = start_date
        while current_date <= end_date:
            year_end = datetime(current_date.year, 12, 31)
            if year_end > end_date:
                year_end = end_date
            date_ranges.append((current_date.strftime('%Y-%m-%d'), year_end.strftime('%Y-%m-%d')))
            current_date = year_end + timedelta(days=1)

    else:
        raise ValueError(
            "Invalid granularity: {g}. Must be one of: "
            "'sum', 'day', 'week', 'iso_week', 'month', 'quarter', 'halfyear', or 'year'.".format(g=granularity)
        )

    return date_ranges

def make_api_request(method, url, params=None, json_body=None):
    """
    Send an HTTP request and log the exact request (request-line, all headers, full body)
    and the exact response (status-line, all headers, full body unless it's JSON),
    so you can see literally everything you send and receive.

    UPDATED:
      - On any requests.exceptions.RequestException we now log AND RAISE,
        so that callers can trigger retry logic instead of silently
        treating the error as an empty response.
    """
    try:
        # 1) Prepare the request so we can inspect the exact bytes
        req = requests.Request(method.upper(), url, headers=HEADERS, params=params, json=json_body)
        prep = req.prepare()

        # 2) Build the raw request text (currently not logged, but ready if needed)
        request_line = f"{prep.method} {prep.path_url} HTTP/1.1"
        headers_block = "\r\n".join(f"{k}: {v}" for k, v in prep.headers.items())
        body = prep.body or b""
        if isinstance(body, bytes):
            try:
                body = body.decode('utf-8')
            except Exception:
                body = repr(body)
        raw_req = f"{request_line}\r\n{headers_block}\r\n\r\n{body}\r\n"
        # log_message(f"RAW REQUEST:\n{raw_req}")

        # 3) Send it
        if method.upper() == 'GET':
            resp = requests.get(url, headers=HEADERS, params=params, timeout=512)
        else:
            resp = requests.post(url, headers=HEADERS, params=params,
                                 json=json_body, timeout=512)

        # 4) Build the raw response text (also optional logging)
        status_line = f"HTTP/1.1 {resp.status_code} {resp.reason}"
        resp_headers = "\r\n".join(f"{k}: {v}" for k, v in resp.headers.items())
        raw_resp = f"{status_line}\r\n{resp_headers}\r\n\r\n"
        ctype = resp.headers.get('Content-Type', '')
        if 'application/json' in ctype.lower():
            raw_resp += "<JSON body omitted>\r\n"
        else:
            raw_resp += resp.text + "\r\n"
        # log_message(f"RAW RESPONSE:\n{raw_resp}")

        # 5) Standard HTTP error handling
        resp.raise_for_status()

        # 6) Try JSON decode (with fallback encoding detection)
        try:
            return resp.json()
        except UnicodeDecodeError:
            import chardet
            enc = chardet.detect(resp.content)['encoding'] or 'cp1251'
            try:
                return json.loads(resp.content.decode(enc))
            except Exception as e2:
                log_message(f"JSON decode failed after re-encoding with {enc}: {e2}")
        except ValueError as e:
            log_message(f"Response content is not JSON: {e}")

        return None

    except requests.exceptions.RequestException as e:
        # NEW: do NOT swallow → log and re-raise for upper retry logic
        err_body = ''
        if getattr(e, 'response', None) is not None:
            try:
                err_body = e.response.text[:300]
            except Exception:
                err_body = '<unable to read response body>'
        log_message(f"HTTP error while calling {url}: {e} – body: {err_body}")
        raise

    except Exception as e:
        # Catch-all for truly unexpected stuff (still re-raise)
        log_message(f"Unexpected error in make_api_request for {url}: {e}")
        raise

def get_data(start_date, end_date, category, marketplace, sort_by, filter_model, endpoint_info, start_row=None, end_row=None, group_by=None, minPrice=None, maxPrice=None, segmentsCnt=None, fbs=None, spp=None):
    # Use the raw category string without manual encoding
    raw_category = category.strip()
    
    # Build the URL by replacing placeholders if necessary
    url = endpoint_info['url']
    
    # Replace placeholders in URL if necessary (e.g., {category}, {item_id}, {seller_id})
    for placeholder in ('{category}', '{item_id}', '{seller_id}', '{sku}', '{id}'):
        if placeholder in url:
            url = url.replace(placeholder, quote_plus(raw_category))
    
    # Prepare query parameters
    params = {
        'path': raw_category,
        'd1': start_date,
        'd2': end_date,
    }
    
    # <- NEW: pass paging parameters on GET as query‑string keys
    if start_row is not None:
        params['startRow'] = start_row
    if end_row is not None:
        params['endRow'] = end_row
        
    # Include optional parameters for price segmentation
    if minPrice is not None:
        params['minPrice'] = minPrice
    if maxPrice is not None:
        params['maxPrice'] = maxPrice
    if segmentsCnt is not None:
        params['segmentsCnt'] = segmentsCnt
    if fbs is not None:
        params['fbs'] = fbs
    if spp is not None:
        params['spp'] = spp

    # Include group_by parameter if provided
    if group_by:
        params['groupBy'] = group_by

    # Item-detail endpoints do not use category/date query keys.
    if '/items/' in endpoint_info['url']:
        params.pop('path', None)
        params.pop('d1', None)
        params.pop('d2', None)
    
    # Remove empty query values to avoid sending incorrect params
    params = {k: v for k, v in params.items() if v is not None and v != ''}

    # Prepare the JSON body only for POST requests
    json_body = None
    if endpoint_info['method'].upper() == 'POST':
        json_body = {
            # Default to 0-based indexing
            'startRow': start_row if start_row is not None else 0,
            'endRow':   end_row   if end_row   is not None else 5000,
            'filterModel': filter_model if filter_model else {},
            'sortModel': sort_by.get('sortModel') if sort_by else []
        }
    
    # Make the API request
    data = make_api_request(
        method=endpoint_info['method'],
        url=url,
        params=params,
        json_body=json_body
    )
    
    return data

# Helper function to construct the filename
# CHANGED: Added `fbs=None` parameter and appended "-fbs{fbs}" if fbs is not None
def construct_filename(start_date, end_date, category, marketplace, granularity, endpoint_name, group_by=None, fbs=None):
    # Ensure dates are in ISO 8601 format (YYYY-MM-DD)
    if isinstance(start_date, datetime):
        start_date_str = start_date.strftime('%Y-%m-%d')
    else:
        start_date_str = start_date

    if isinstance(end_date, datetime):
        end_date_str = end_date.strftime('%Y-%m-%d')
    else:
        end_date_str = end_date

    # Sanitize and format the category
    sanitized_category = re.sub(r'[^\w\-]', '_', category.strip().lower())

    # Construct the filename with standardized separators and ordering
    filename = f"{marketplace.lower()}-{endpoint_name.lower()}-{granularity.lower()}"
    if group_by:
        filename += f"-groupby_{group_by.lower()}"
    if fbs is not None:
        filename += f"-fbs{fbs}"
    filename += f"-{start_date_str}_{end_date_str}-{sanitized_category}.json"
    return filename

# Function to save the data as JSON
def save_data_to_file(file_path, data):
    with open(file_path, 'w', encoding='utf-8') as file:
        json.dump(data, file, ensure_ascii=False, indent=4)
    log_message(f'Data saved to file: {file_path}')

# Function to generate a unique key for each request
def generate_request_key(endpoint_url, start_date, end_date, category, marketplace, fbs=None):
    if fbs is None:
        return f"{endpoint_url}|{start_date}|{end_date}|{category}|{marketplace}"
    else:
        return f"{endpoint_url}|{start_date}|{end_date}|{category}|{marketplace}|fbs={fbs}"

def fetch_data(start_date, end_date, marketplace, sort_by, filter_model, path,
               output_dir, start_row=None, end_row=None, endpoint_info=None, granularity='sum',
               group_by=None, check_existing_files=True, minPrice=None, maxPrice=None,
               segmentsCnt=None, fbs=None, spp=None,
               paginate=True, page_size=5000, intra_request_delay=0.15,
               row_base=0):
    """
    Fetch data for the given (start_date, end_date, path, marketplace, endpoint_info)
    and save full JSON files per date-range.

    Behaviour w.r.t. errors:
      - Each page (or single-shot request when paginate=False) is retried
        PAGE_RETRIES times with exponential backoff.
      - If a request succeeds after earlier failures, you get a `[... FIXED]` log.
      - If all attempts fail, you get a `[... FAILURE]` log and this function raises.
      - On any raised error for a given date-range, NO file is written for that range.
        Only completely successful ranges produce files.
    """
    # Per-page / per-request retry config
    PAGE_RETRIES = 3
    PAGE_BACKOFF_BASE = intra_request_delay if intra_request_delay is not None else 0.5

    # Ensure output directory exists
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    # Generate date ranges based on granularity
    date_ranges = generate_date_ranges(start_date, end_date, granularity)

    # Construct expected filenames and paths
    endpoint_name = endpoint_info['url'].split('/')[-1]
    expected_files = []
    for start, end in date_ranges:
        filename = construct_filename(
            start, end, path, marketplace, granularity,
            endpoint_name, group_by=group_by, fbs=fbs
        )
        file_path = os.path.join(output_dir, filename)
        expected_files.append((start, end, file_path))

    # Create a set of existing files for fast lookup
    existing_files_set = set()
    if check_existing_files:
        existing_files = os.listdir(output_dir)
        existing_files_set = set(existing_files)

    for start, end, file_path in expected_files:
        try:
            filename = os.path.basename(file_path)

            # Skip existing files
            if check_existing_files and filename in existing_files_set:
                log_message(f"File already exists, skipping API request: {file_path}")
                continue

            log_message(
                f"Fetching data for category '{path}' from {start} to {end} "
                f"using endpoint '{endpoint_info['url']}'"
            )

            # ------------------------------------------------------------------
            # Non-paginated branch
            # ------------------------------------------------------------------
            if not paginate:
                data = None
                for attempt in range(1, PAGE_RETRIES + 1):
                    try:
                        data = get_data(
                            start, end, path, marketplace, sort_by, filter_model, endpoint_info,
                            minPrice=minPrice, maxPrice=maxPrice, segmentsCnt=segmentsCnt,
                            fbs=fbs, spp=spp, group_by=group_by,
                            start_row=start_row, end_row=end_row
                        )

                        # If there was at least one prior failure, mark as fixed
                        if attempt > 1:
                            log_message(
                                f"[NON-PAGINATED FIXED] '{path}' [{start}..{end}] "
                                f"succeeded on retry attempt {attempt}; previous error considered fixed."
                            )
                        break  # success

                    except Exception as e:
                        if attempt == PAGE_RETRIES:
                            log_message(
                                f"[NON-PAGINATED FAILURE] '{path}' [{start}..{end}] "
                                f"failed after {PAGE_RETRIES} attempts; error was not fixed: {e}"
                            )
                            # IMPORTANT: raise -> caller sees failure, NO file is written
                            raise

                        delay = PAGE_BACKOFF_BASE * (2 ** (attempt - 1))
                        log_message(
                            f"[NON-PAGINATED RETRY] error for '{path}' [{start}..{end}] "
                            f"(attempt {attempt}/{PAGE_RETRIES}): {e}; "
                            f"retrying in {delay:.2f}s"
                        )
                        time.sleep(delay)

                if data:
                    save_data_to_file(file_path, data)
                time.sleep(0.1)
                continue

            # ------------------------------------------------------------------
            # Paginated branch
            # ------------------------------------------------------------------
            effective_start = start_row if start_row is not None else row_base
            requested_end = end_row  # None means fetch all

            if not isinstance(page_size, int) or page_size <= 0:
                page_size = 5000

            combined_rows = []
            combined_error = False
            combined_filter = filter_model if isinstance(filter_model, (list, dict)) else {}
            combined_sort = sort_by.get('sortModel') if isinstance(sort_by, dict) else []

            total_reported = None
            cursor = effective_start
            page_idx = 0
            MAX_PAGES = 10000  # Hard limit to prevent infinite loops

            while page_idx < MAX_PAGES:
                page_end = cursor + page_size - 1
                if requested_end is not None:
                    page_end = min(page_end, requested_end)

                log_message(
                    f"→ Page {page_idx + 1}: rows {cursor}-{page_end} "
                    f"for '{path}' [{start}..{end}]"
                )

                # ---- Per-page retry with exponential backoff ----
                page = None
                last_exception = None
                for attempt in range(1, PAGE_RETRIES + 1):
                    try:
                        page = get_data(
                            start, end, path, marketplace, sort_by, filter_model, endpoint_info,
                            minPrice=minPrice, maxPrice=maxPrice, segmentsCnt=segmentsCnt,
                            fbs=fbs, spp=spp, group_by=group_by,
                            start_row=cursor, end_row=page_end
                        )
                        last_exception = None

                        if attempt > 1:
                            log_message(
                                f"[PAGE FIXED] '{path}' rows {cursor}-{page_end} "
                                f"succeeded on retry attempt {attempt}; previous error considered fixed."
                            )
                        break  # success

                    except Exception as e:
                        last_exception = e
                        if attempt == PAGE_RETRIES:
                            log_message(
                                f"[PAGE FAILURE] '{path}' rows {cursor}-{page_end} "
                                f"failed after {PAGE_RETRIES} attempts; error was not fixed: {e}"
                            )
                            # IMPORTANT: raise -> NO file is written for this date-range
                            raise

                        delay = PAGE_BACKOFF_BASE * (2 ** (attempt - 1))
                        log_message(
                            f"[PAGE RETRY] error for '{path}' rows {cursor}-{page_end} "
                            f"(attempt {attempt}/{PAGE_RETRIES}): {e}; "
                            f"retrying in {delay:.2f}s"
                        )
                        time.sleep(delay)

                if last_exception is not None:
                    # Defensive; should not be reached because we re-raise above
                    raise last_exception

                rows = _extract_rows(page)
                if not rows:
                    log_message(f"No rows returned for page {page_idx + 1}, stopping pagination")
                    break

                # Capture total from first page
                if page_idx == 0 and isinstance(page, dict):
                    total_candidate = page.get('total')
                    total_reported = total_candidate if isinstance(total_candidate, int) else None
                    combined_error = bool(page.get('error', False))
                    if 'filterModel' in page:
                        combined_filter = page['filterModel']
                    if 'sortModel' in page:
                        combined_sort = page['sortModel']

                combined_rows.extend(rows)
                page_idx += 1
                cursor += len(rows)

                # Stop if we've reached or exceeded the requested end
                if requested_end is not None and cursor > requested_end:
                    log_message(
                        f"Cursor {cursor} exceeded requested_end {requested_end}, stopping"
                    )
                    break

                # Stop if we've fetched all reported rows
                if total_reported is not None and cursor >= total_reported:
                    log_message(
                        f"Cursor {cursor} reached or exceeded total_reported {total_reported}, stopping"
                    )
                    break

                # Inter-page throttle (keeps original pacing)
                time.sleep(intra_request_delay if intra_request_delay is not None else 0.15)

            # Finalize the result and SAVE ONLY if all pages finished without raising
            result_to_save = {
                'data': combined_rows,
                'total': total_reported if total_reported is not None else len(combined_rows),
                'error': combined_error,
                'startRow': effective_start,
                'endRow': effective_start + max(len(combined_rows) - 1, 0),
                'filterModel': combined_filter if combined_filter is not None else {},
                'sortModel': combined_sort if combined_sort is not None else []
            }
            save_data_to_file(file_path, result_to_save)
            time.sleep(0.1)

        except Exception as e:
            # IMPORTANT:
            # - We log a per-date-range error
            # - We RE-RAISE so the async layer can retry / mark as failure
            # - Because we raise, no file is written for this (start, end, path) iteration.
            log_message(f"[RANGE FAILURE] Unexpected error while fetching data for "
                        f"{start} to {end} (category '{path}'): {e}")
            raise

