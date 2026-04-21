import logging
import os
import re
from concurrent.futures import ProcessPoolExecutor, as_completed
import csv
from typing import Dict, Any, List, Set, Tuple

import orjson  # fast JSON library

# -------------------------------------------------
# CONSTANTS
# -------------------------------------------------
DATA_TYPES = [
    "sellers",
    "by_date",
    "price_segmentation",
    "sku",
    "sellers_2",
    "brand_categories",
]
MARKETPLACES = ["wb", "ym"]

BASE_ROOT = r"D:\Desktop\Проекты\in progress\2025-11-19 - школьная форма"
BASE_PATH = fr"{BASE_ROOT}\data"
BASE_OUT = fr"{BASE_ROOT}\data_2"

# Control whether to append marketplace suffix for **single-marketplace** columns
RENAME_SINGLE_MP_COLUMNS = True  # set to False to skip suffixing

REGEX = re.compile(r"^.*-fbs(\d)-(\d{4}-\d{2}-\d{2}_\d{4}-\d{2}-\d{2})-(.+)\.json$")

# Columns that should NEVER be suffixed
RESERVED_COLS = {"marketplace", "category", "category_mpstats", "period", "fbs"}

# User-requested columns we actually care about from the raw data
USER_KEEP_COLS = {
    "id",
    "name",
    "brand",
    "color",
    "revenue",
    "thumb_middle",
    "url",
}

# Final set of columns we keep at all (meta + user fields)
KEEP_COLS = USER_KEEP_COLS | RESERVED_COLS


# -------------------------------------------------
# HELPERS
# -------------------------------------------------
def ensure_dir(path: str) -> None:
    """Create folder if it doesn't exist."""
    if not os.path.exists(path):
        os.makedirs(path)


def parse_filename(filename: str) -> Tuple[int, str, str]:
    """Extract fbs, period and category from file name using REGEX."""
    m = REGEX.match(filename)
    if m:
        fbs_value = int(m.group(1))
        date_period = m.group(2)
        category = m.group(3).replace("_", " ")
    else:
        fbs_value = 0
        date_period = "Unknown"
        category = "Unknown"
    return fbs_value, date_period, category


def iter_json_array_objects(
    file_path: str,
    logger: logging.Logger | None = None,
    chunk_size: int = 16 * 1024 * 1024,  # 16 MB chunks (streaming)
):
    """
    Streaming parser for a JSON array (possibly wrapped in {"data": [...]})
    that yields each object as a dict.

    It:
      - Searches for the first '[' (assumed to start the main array),
      - Then tracks top-level `{ ... }` objects by brace depth,
      - orjson.loads each complete object and yields it,
      - If the file is truncated, the last incomplete object is simply ignored.

    This works both for:
      - {"data": [ {...}, {...}, ... ]}
      - [ {...}, {...}, ... ]
    """
    SEARCH_ARRAY = 0
    IN_ARRAY = 1
    DONE = 2

    state = SEARCH_ARRAY
    in_string = False
    escape = False
    depth = 0  # brace depth for { }
    obj_buf: List[str] = []

    with open(file_path, "r", encoding="utf-8") as fh:
        while True:
            chunk = fh.read(chunk_size)
            if not chunk:
                break

            for ch in chunk:
                # Handle string / escape state globally
                if in_string:
                    if depth > 0:
                        obj_buf.append(ch)
                    if escape:
                        escape = False
                    elif ch == "\\":
                        escape = True
                    elif ch == '"':
                        in_string = False
                    continue
                else:
                    if ch == '"':
                        in_string = True
                        if state == IN_ARRAY and depth > 0:
                            obj_buf.append(ch)
                        continue

                # Not in string here
                if state == SEARCH_ARRAY:
                    # Look for the main '[' that starts the array
                    if ch == "[":
                        state = IN_ARRAY
                        depth = 0
                        obj_buf = []
                    # everything else is ignored
                    continue

                if state == IN_ARRAY:
                    if ch == "{":
                        if depth == 0:
                            # starting a new object
                            obj_buf = ["{"]
                        else:
                            obj_buf.append("{")
                        depth += 1
                    elif ch == "}":
                        if depth > 0:
                            depth -= 1
                            obj_buf.append("}")
                            if depth == 0:
                                # complete object
                                obj_text = "".join(obj_buf)
                                try:
                                    obj = orjson.loads(obj_text)
                                except Exception as e:
                                    if logger:
                                        logger.error(
                                            f"iter_json_array_objects: failed to parse one object in "
                                            f"{os.path.basename(file_path)}: {e!r}"
                                        )
                                else:
                                    yield obj
                                obj_buf = []
                        # if depth <= 0, stray '}', just ignore
                    elif ch == "]" and depth == 0:
                        # end of array
                        state = DONE
                        break
                    else:
                        if depth > 0:
                            obj_buf.append(ch)

            if state == DONE:
                break


def worker_process_file(args: tuple[str, str, str]) -> Dict[str, Any]:
    """
    Worker: stream a single JSON file, enrich each record, filter fields,
    and write it to a temporary NDJSON file. Return metadata: which
    columns appeared, row count.

    Parameters
    ----------
    args : (file_path, marketplace, tmp_path)
    """
    file_path, marketplace, tmp_path = args
    filename = os.path.basename(file_path)

    logging.basicConfig(
        level=logging.INFO,
        format="[%(processName)s] %(levelname)s - %(message)s",
    )
    logger = logging.getLogger()
    logger.info(f"Start parsing {filename} ({marketplace})")

    fbs_value, date_period, category = parse_filename(filename)

    cols: Set[str] = set()
    n_rows = 0

    ensure_dir(os.path.dirname(tmp_path))

    with open(tmp_path, "w", encoding="utf-8") as out_f:
        for item in iter_json_array_objects(file_path, logger):
            # Enrich each record
            item["category_mpstats"] = item.pop("category", None)
            item["category"] = category
            item["marketplace"] = marketplace
            item.setdefault("period", date_period)
            item["fbs"] = fbs_value

            # EARLY FILTERING: keep only the columns we actually care about
            item = {k: v for k, v in item.items() if k in KEEP_COLS}

            if not item:
                # If nothing left after filtering, skip this record
                continue

            cols.update(item.keys())

            # orjson.dumps returns bytes, decode to str for text file
            out_f.write(orjson.dumps(item).decode("utf-8"))
            out_f.write("\n")

            n_rows += 1
            # periodic progress log per big file
            if n_rows % 100_000 == 0:
                logger.info(f"{filename}: {n_rows:,} rows processed so far")

    logger.info(f"Finished {filename}: {n_rows:,} rows → {tmp_path}")
    return {
        "tmp_path": tmp_path,
        "marketplace": marketplace,
        "columns": list(cols),
        "rows": n_rows,
        "filename": filename,
    }


# -------------------------------------------------
# MAIN
# -------------------------------------------------
def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )
    logger = logging.getLogger(__name__)

    ensure_dir(BASE_OUT)

    for data_type in DATA_TYPES:
        logger.info(f"=== {data_type.upper()} ===")

        out_dir = os.path.join(BASE_OUT, data_type)
        tmp_dir = os.path.join(out_dir, "_tmp")

        ensure_dir(out_dir)
        ensure_dir(tmp_dir)

        # Build list of (file_path, marketplace, tmp_path) tasks for this data_type
        tasks: List[tuple[str, str, str]] = []

        for mp in MARKETPLACES:
            in_dir = os.path.join(BASE_PATH, mp, data_type, "raw")
            if not os.path.exists(in_dir):
                logger.warning(f"Missing folder: {in_dir}")
                continue

            file_list = [f for f in os.listdir(in_dir) if f.endswith(".json")]
            file_list.sort()

            for idx, fname in enumerate(file_list):
                file_path = os.path.join(in_dir, fname)
                tmp_path = os.path.join(
                    tmp_dir,
                    f"{mp}_{idx:05d}.ndjson",
                )
                tasks.append((file_path, mp, tmp_path))

        if not tasks:
            logger.warning("No JSONs found – skipping")
            continue

        logger.info(f"{data_type}: {len(tasks)} JSON files to process")

        # -----------------------------------
        # Parallel fan-out (streaming)
        # -----------------------------------
        results: List[Dict[str, Any]] = []

        # Use up to 8 workers, but do not exceed CPU count
        cpu_count = os.cpu_count() or 1
        max_workers = min(7, cpu_count)

        from tqdm import tqdm  # local import to avoid issues if tqdm missing

        with ProcessPoolExecutor(max_workers=max_workers) as pool:
            futures = {pool.submit(worker_process_file, t): t for t in tasks}
            for fut in tqdm(
                as_completed(futures),
                total=len(futures),
                desc=f"Parsing {data_type}",
                unit="file",
            ):
                file_path, mp, tmp_path = futures[fut]
                try:
                    res = fut.result()
                    results.append(res)
                except Exception as exc:
                    logger.error(f"{os.path.basename(file_path)} – {exc}")

        if not results:
            logger.warning("All parses failed – skipping save")
            continue

        # -----------------------------------
        # Build col2mp mapping & final column names
        # -----------------------------------
        col2mp: Dict[str, Set[str]] = {}
        all_cols: Set[str] = set()
        total_rows = 0

        for res in results:
            mp = res["marketplace"]
            cols = res["columns"]
            total_rows += res["rows"]
            for c in cols:
                all_cols.add(c)
                col2mp.setdefault(c, set()).add(mp)

        if not all_cols:
            logger.warning(f"{data_type}: no columns found after filtering – skipping")
            continue

        # Rename map: original_col -> final_col
        rename_map: Dict[str, str] = {}
        for col in all_cols:
            if col in RESERVED_COLS:
                rename_map[col] = col
            else:
                mps = col2mp.get(col, set())
                if RENAME_SINGLE_MP_COLUMNS and len(mps) == 1:
                    mp = next(iter(mps))
                    rename_map[col] = f"{mp}_{col}"
                else:
                    rename_map[col] = col

        # Build final ordered list of columns
        final_cols: List[str] = []

        # 1) reserved columns in a nice order (only if present)
        for r in ["marketplace", "category", "category_mpstats", "period", "fbs"]:
            if r in all_cols:
                final_cols.append(rename_map[r])

        # 2) user-requested columns (id, name, ...) in a stable order if present
        for u in ["id", "name", "brand", "color", "revenue", "thumb_middle", "url"]:
            if u in all_cols:
                mapped = rename_map[u]
                if mapped not in final_cols:
                    final_cols.append(mapped)

        # 3) any remaining columns (unlikely, but for completeness)
        others = sorted(
            c for c in set(rename_map.values()) if c not in final_cols
        )
        final_cols.extend(others)

        logger.info(
            f"{data_type}: total rows {total_rows:,}, final columns {len(final_cols)}"
        )

        # Prebuild a base row filled with 0 (keeps your original semantics)
        base_row: Dict[str, Any] = {col: 0 for col in final_cols}

        # -----------------------------------
        # Final write: combined CSV only (no JSON)
        # -----------------------------------
        csv_out = os.path.join(out_dir, "combined_data.csv")

        logger.info(f"{data_type}: writing combined CSV...")

        with open(csv_out, "w", encoding="utf-8-sig", newline="") as csv_f:
            writer = csv.DictWriter(csv_f, fieldnames=final_cols, quoting=csv.QUOTE_ALL)
            writer.writeheader()

            for res in results:
                tmp_path = res["tmp_path"]

                if res["rows"] == 0:
                    # nothing in this file, skip
                    try:
                        os.remove(tmp_path)
                    except OSError:
                        pass
                    continue

                with open(tmp_path, "r", encoding="utf-8") as tmp_f:
                    for line in tmp_f:
                        if not line.strip():
                            continue

                        item = orjson.loads(line)

                        # Build a full row with defaults (0 for missing)
                        row = base_row.copy()
                        for old_col, value in item.items():
                            new_col = rename_map.get(old_col)
                            if not new_col:
                                continue
                            if value is None:
                                value = 0
                            row[new_col] = value

                        writer.writerow(row)

                # Clean up temp file
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass

        logger.info(
            f"{data_type}: saved {total_rows:,} rows → {csv_out}"
        )

    logger.info("✓ All data types processed with streaming + multi-core power (orjson, filtered, CSV-only).")


if __name__ == "__main__":
    main()
