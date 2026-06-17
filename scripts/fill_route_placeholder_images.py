#!/usr/bin/env python
"""
Backfill Route.cover_image_url with deterministic placeholder images.

Workflow:
1. Query routes with missing cover_image_url.
2. Download placeholder images from Picsum using a stable seed.
3. Write a manifest CSV under outputs/.
4. Batch update Route.cover_image_url for successful downloads.

Usage examples:

    python scripts\\fill_route_placeholder_images.py --limit 50
    python scripts\\fill_route_placeholder_images.py --dry-run --limit 20
    python scripts\\fill_route_placeholder_images.py --route-ids 1115,1117,1123 --overwrite
"""

from __future__ import annotations

import argparse
import csv
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

try:
    import pymysql
except ImportError as exc:  # pragma: no cover - runtime dependency
    raise SystemExit(
        "Missing dependency: pymysql. Activate the project environment before running this script."
    ) from exc

try:
    from dotenv import load_dotenv
except ImportError as exc:  # pragma: no cover - runtime dependency
    raise SystemExit(
        "Missing dependency: python-dotenv. Activate the project environment before running this script."
    ) from exc


PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_ENV = PROJECT_ROOT / "backend" / ".env"
IMAGE_DIR = PROJECT_ROOT / "image" / "routes"
OUTPUT_DIR = PROJECT_ROOT / "outputs"
DEFAULT_TIMEOUT = 15
DEFAULT_WORKERS = 16
DEFAULT_RETRIES = 3
DEFAULT_LIMIT = 50
PLACEHOLDER_TEMPLATE = "https://picsum.photos/seed/{route_id}/800/600.jpg"
CANDIDATE_MODES = ("needs-backfill", "empty-db", "missing-file", "all")


@dataclass(frozen=True)
class DBConfig:
    host: str
    port: int
    user: str
    password: str
    database: str
    charset: str


@dataclass(frozen=True)
class RouteRecord:
    route_id: int
    cover_image_url: str | None


@dataclass
class DownloadResult:
    route_id: int
    source_url: str
    local_path: str
    db_path: str
    status: str
    error: str = ""


def db_path_to_local(raw_path: str | None) -> Path | None:
    if not raw_path:
        return None
    cleaned = str(raw_path).replace("\\", "/").lstrip("/")
    if not cleaned:
        return None
    return PROJECT_ROOT / cleaned


def load_config() -> DBConfig:
    load_dotenv(BACKEND_ENV)
    return DBConfig(
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "CityPulse"),
        charset=os.getenv("DB_CHARSET", "utf8mb4"),
    )


def connect_db(config: DBConfig):
    return pymysql.connect(
        host=config.host,
        port=config.port,
        user=config.user,
        password=config.password,
        database=config.database,
        charset=config.charset,
        autocommit=False,
        cursorclass=pymysql.cursors.DictCursor,
    )


def route_needs_backfill(route: RouteRecord, candidate_mode: str) -> bool:
    db_is_empty = route.cover_image_url is None or not str(route.cover_image_url).strip()
    local_path = db_path_to_local(route.cover_image_url)
    file_missing = local_path is None or not local_path.exists()

    if candidate_mode == "empty-db":
        return db_is_empty
    if candidate_mode == "missing-file":
        return file_missing
    if candidate_mode == "all":
        return True
    return db_is_empty or file_missing


def fetch_candidate_routes(
    config: DBConfig,
    limit: int | None,
    candidate_mode: str,
) -> list[RouteRecord]:
    sql = """
        SELECT `route_id`, `cover_image_url`
        FROM `Route`
        ORDER BY `route_id`
    """

    with connect_db(config) as conn:
        with conn.cursor() as cursor:
            cursor.execute(sql)
            rows = cursor.fetchall()

    routes = [
        RouteRecord(route_id=int(row["route_id"]), cover_image_url=row["cover_image_url"])
        for row in rows
    ]
    candidates = [route for route in routes if route_needs_backfill(route, candidate_mode)]
    if limit is not None:
        return candidates[:limit]
    return candidates


def fetch_routes_by_ids(config: DBConfig, route_ids: list[int]) -> list[RouteRecord]:
    if not route_ids:
        return []

    placeholders = ", ".join(["%s"] * len(route_ids))
    sql = f"""
        SELECT `route_id`, `cover_image_url`
        FROM `Route`
        WHERE `route_id` IN ({placeholders})
        ORDER BY `route_id`
    """
    with connect_db(config) as conn:
        with conn.cursor() as cursor:
            cursor.execute(sql, route_ids)
            rows = cursor.fetchall()

    return [
        RouteRecord(route_id=int(row["route_id"]), cover_image_url=row["cover_image_url"])
        for row in rows
    ]


def write_backup_csv(routes: Iterable[RouteRecord], timestamp: str) -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    backup_path = OUTPUT_DIR / f"route_cover_backup_{timestamp}.csv"
    with backup_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["route_id", "old_cover_image_url"])
        for route in routes:
            writer.writerow([route.route_id, route.cover_image_url or ""])
    return backup_path


def source_url_for(route_id: int) -> str:
    return PLACEHOLDER_TEMPLATE.format(route_id=route_id)


def file_paths_for(route_id: int) -> tuple[Path, str]:
    local_path = IMAGE_DIR / f"{route_id}.jpg"
    db_path = f"/image/routes/{route_id}.jpg"
    return local_path, db_path


def download_route_image(route: RouteRecord, timeout: int, retries: int, overwrite: bool) -> DownloadResult:
    source_url = source_url_for(route.route_id)
    local_path, db_path = file_paths_for(route.route_id)
    local_path.parent.mkdir(parents=True, exist_ok=True)

    if local_path.exists() and not overwrite:
        return DownloadResult(
            route_id=route.route_id,
            source_url=source_url,
            local_path=str(local_path.relative_to(PROJECT_ROOT)).replace("\\", "/"),
            db_path=db_path,
            status="success",
        )

    headers = {"User-Agent": "CityPulse Placeholder Image Importer/1.0"}
    last_error = "unknown"
    for attempt in range(1, retries + 1):
        try:
            request = Request(source_url, headers=headers)
            with urlopen(request, timeout=timeout) as response:
                content_type = response.headers.get("Content-Type", "")
                data = response.read()

            if "image" not in content_type.lower():
                last_error = f"unexpected_content_type:{content_type or 'missing'}"
                raise ValueError(last_error)
            if not data:
                last_error = "empty_response"
                raise ValueError(last_error)

            local_path.write_bytes(data)
            return DownloadResult(
                route_id=route.route_id,
                source_url=source_url,
                local_path=str(local_path.relative_to(PROJECT_ROOT)).replace("\\", "/"),
                db_path=db_path,
                status="success",
            )
        except HTTPError as exc:
            last_error = f"http_{exc.code}"
        except URLError as exc:
            last_error = f"url_error:{exc.reason}"
        except Exception as exc:  # pragma: no cover - network/runtime variance
            last_error = str(exc)

        if attempt < retries:
            time.sleep(0.8 * attempt)

    return DownloadResult(
        route_id=route.route_id,
        source_url=source_url,
        local_path="",
        db_path=db_path,
        status="failed",
        error=last_error,
    )


def download_all(
    routes: list[RouteRecord],
    workers: int,
    timeout: int,
    retries: int,
    overwrite: bool,
) -> list[DownloadResult]:
    if not routes:
        return []

    results: list[DownloadResult] = []
    with ThreadPoolExecutor(max_workers=workers) as executor:
        future_map = {
            executor.submit(download_route_image, route, timeout, retries, overwrite): route.route_id
            for route in routes
        }
        for future in as_completed(future_map):
            results.append(future.result())

    results.sort(key=lambda item: item.route_id)
    return results


def write_manifest(results: Iterable[DownloadResult], timestamp: str) -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    manifest_path = OUTPUT_DIR / f"route_cover_fill_manifest_{timestamp}.csv"
    with manifest_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["route_id", "source_url", "local_path", "db_path", "status", "error"])
        for item in results:
            writer.writerow(
                [item.route_id, item.source_url, item.local_path, item.db_path, item.status, item.error]
            )
    return manifest_path


def update_database(config: DBConfig, results: Iterable[DownloadResult], batch_size: int) -> int:
    successful = [(item.db_path, item.route_id) for item in results if item.status == "success"]
    if not successful:
        return 0

    sql = """
        UPDATE `Route`
        SET `cover_image_url` = %s
        WHERE `route_id` = %s
    """
    updated = 0
    with connect_db(config) as conn:
        with conn.cursor() as cursor:
            for start in range(0, len(successful), batch_size):
                chunk = successful[start : start + batch_size]
                cursor.executemany(sql, chunk)
                conn.commit()
                updated += len(chunk)
    return updated


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Backfill route placeholder cover images.")
    parser.add_argument("--limit", type=int, default=DEFAULT_LIMIT, help="Number of routes to process.")
    parser.add_argument(
        "--route-ids",
        type=str,
        default="",
        help="Comma-separated route IDs to process directly.",
    )
    parser.add_argument(
        "--candidate-mode",
        choices=CANDIDATE_MODES,
        default="needs-backfill",
        help="Which routes should be treated as candidates for backfill.",
    )
    parser.add_argument("--workers", type=int, default=DEFAULT_WORKERS, help="Concurrent download workers.")
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT, help="Per-request timeout in seconds.")
    parser.add_argument("--retries", type=int, default=DEFAULT_RETRIES, help="Download retry attempts.")
    parser.add_argument("--batch-size", type=int, default=200, help="DB update batch size.")
    parser.add_argument("--overwrite", action="store_true", help="Re-download images even if local files exist.")
    parser.add_argument("--dry-run", action="store_true", help="Download and write manifest without updating DB.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    config = load_config()

    route_ids = [int(part.strip()) for part in args.route_ids.split(",") if part.strip()]
    if route_ids:
        routes = fetch_routes_by_ids(config, route_ids)
    else:
        routes = fetch_candidate_routes(config, args.limit, args.candidate_mode)
    if not routes:
        print("No candidate routes found.")
        return 0

    backup_path = write_backup_csv(routes, timestamp)
    results = download_all(
        routes=routes,
        workers=args.workers,
        timeout=args.timeout,
        retries=args.retries,
        overwrite=args.overwrite,
    )
    manifest_path = write_manifest(results, timestamp)

    success_count = sum(1 for item in results if item.status == "success")
    failure_count = len(results) - success_count
    updated_count = 0
    if not args.dry_run:
        updated_count = update_database(config, results, args.batch_size)

    print(f"Candidates: {len(routes)}")
    print(f"Downloaded: {success_count}")
    print(f"Failed: {failure_count}")
    print(f"DB updated: {updated_count}")
    print(f"Backup CSV: {backup_path}")
    print(f"Manifest CSV: {manifest_path}")
    if failure_count:
        print("Inspect the manifest CSV for failed route IDs.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
