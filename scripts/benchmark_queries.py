#!/usr/bin/env python
"""
Benchmark key CityPulse read queries with latency stats and EXPLAIN ANALYZE output.

Usage:
    D:\06_envs\db_env\python.exe scripts\benchmark_queries.py --scenario core --iterations 300
"""

from __future__ import annotations

import argparse
import json
import os
import statistics
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

import pymysql
from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_ENV = PROJECT_ROOT / "backend" / ".env"
OUTPUT_ROOT = PROJECT_ROOT / "outputs" / "benchmarks"


@dataclass(frozen=True)
class DBConfig:
    host: str
    port: int
    user: str
    password: str
    database: str
    charset: str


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
        autocommit=True,
        cursorclass=pymysql.cursors.DictCursor,
    )


def ensure_output_dir() -> Path:
    path = OUTPUT_ROOT
    path.mkdir(parents=True, exist_ok=True)
    return path


def percentile(values: Sequence[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    pos = (len(ordered) - 1) * pct
    low = int(pos)
    high = min(low + 1, len(ordered) - 1)
    weight = pos - low
    return ordered[low] * (1 - weight) + ordered[high] * weight


def fetch_single_value(cursor, sql: str, params: Tuple[Any, ...] = ()) -> Any:
    cursor.execute(sql, params)
    row = cursor.fetchone()
    if not row:
        return None
    return next(iter(row.values()))


def pick_parameters(config: DBConfig) -> Dict[str, Any]:
    with connect_db(config) as conn:
        with conn.cursor() as cursor:
            city_id = fetch_single_value(
                cursor,
                """
                SELECT `city_id`
                FROM `Route`
                WHERE `status` = 'published'
                GROUP BY `city_id`
                ORDER BY COUNT(*) DESC, `city_id`
                LIMIT 1
                """,
            )
            route_id = fetch_single_value(
                cursor,
                """
                SELECT `route_id`
                FROM `Route`
                WHERE `status` = 'published'
                ORDER BY `route_id`
                LIMIT 1
                """,
            )
            review_route_id = fetch_single_value(
                cursor,
                """
                SELECT `route_id`
                FROM `Review`
                GROUP BY `route_id`
                ORDER BY COUNT(*) DESC, `route_id`
                LIMIT 1
                """,
            )
            return {
                "city_id": city_id,
                "route_id": route_id,
                "review_route_id": review_route_id or route_id,
            }


def query_definitions(params: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    return {
        "Q1_route_homepage": {
            "sql": """
                SELECT
                    r.`route_id`,
                    r.`route_name`,
                    r.`city_id`,
                    r.`estimated_duration`,
                    rs.`avg_rating`,
                    rs.`popularity_score`
                FROM `Route` r
                JOIN `Route_Stats` rs ON r.`route_id` = rs.`route_id`
                WHERE r.`city_id` = %s
                  AND r.`status` = 'published'
                  AND r.`estimated_duration` <= 120
                ORDER BY rs.`popularity_score` DESC
                LIMIT 20
            """,
            "params": (params["city_id"],),
        },
        "Q3_route_detail_poi": {
            "sql": """
                SELECT
                    rp.`sequence_order`,
                    p.`poi_name`,
                    p.`latitude`,
                    p.`longitude`,
                    rp.`segment_distance`,
                    rp.`estimated_time`
                FROM `Route_POI` rp
                JOIN `POI` p ON rp.`poi_id` = p.`poi_id`
                WHERE rp.`route_id` = %s
                ORDER BY rp.`sequence_order`
            """,
            "params": (params["route_id"],),
        },
        "Q4_route_reviews": {
            "sql": """
                SELECT
                    rev.`review_id`,
                    rev.`rating`,
                    rev.`comment`,
                    rev.`review_time`
                FROM `Review` rev
                WHERE rev.`route_id` = %s
                ORDER BY rev.`review_time` DESC
                LIMIT 50
            """,
            "params": (params["review_route_id"],),
        },
        "Q5_city_hot_stats": {
            "sql": """
                SELECT
                    r.`city_id`,
                    COUNT(*) AS route_count,
                    AVG(rs.`avg_rating`) AS avg_rating,
                    AVG(rs.`popularity_score`) AS avg_hot
                FROM `Route` r
                JOIN `Route_Stats` rs ON r.`route_id` = rs.`route_id`
                WHERE r.`status` = 'published'
                GROUP BY r.`city_id`
                ORDER BY avg_hot DESC
            """,
            "params": (),
        },
    }


def warmup(cursor, sql: str, params: Tuple[Any, ...], runs: int) -> None:
    for _ in range(runs):
        cursor.execute(sql, params)
        cursor.fetchall()


def run_once(cursor, sql: str, params: Tuple[Any, ...]) -> Tuple[float, int]:
    start_ns = time.perf_counter_ns()
    cursor.execute(sql, params)
    rows = cursor.fetchall()
    elapsed_ms = (time.perf_counter_ns() - start_ns) / 1_000_000
    return elapsed_ms, len(rows)


def benchmark_single_query(
    config: DBConfig,
    query_name: str,
    sql: str,
    params: Tuple[Any, ...],
    warmup_runs: int,
    iterations: int,
) -> Dict[str, Any]:
    latencies: List[float] = []
    row_counts: List[int] = []
    with connect_db(config) as conn:
        with conn.cursor() as cursor:
            warmup(cursor, sql, params, warmup_runs)
            for _ in range(iterations):
                latency_ms, row_count = run_once(cursor, sql, params)
                latencies.append(latency_ms)
                row_counts.append(row_count)

            cursor.execute("EXPLAIN " + sql, params)
            explain_rows = cursor.fetchall()

            analyze_rows = []
            try:
                cursor.execute("EXPLAIN ANALYZE " + sql, params)
                analyze_rows = cursor.fetchall()
            except Exception as exc:  # pragma: no cover - depends on server version/config
                analyze_rows = [{"warning": str(exc)}]

    total_seconds = sum(latencies) / 1000.0
    return {
        "query_name": query_name,
        "iterations": iterations,
        "avg_ms": round(statistics.mean(latencies), 3),
        "min_ms": round(min(latencies), 3),
        "max_ms": round(max(latencies), 3),
        "p50_ms": round(percentile(latencies, 0.50), 3),
        "p95_ms": round(percentile(latencies, 0.95), 3),
        "p99_ms": round(percentile(latencies, 0.99), 3),
        "qps": round(iterations / total_seconds, 3) if total_seconds > 0 else 0.0,
        "avg_rows_returned": round(statistics.mean(row_counts), 2),
        "explain": explain_rows,
        "explain_analyze": analyze_rows,
    }


def _worker_task(
    config: DBConfig,
    sql: str,
    params: Tuple[Any, ...],
    iterations: int,
) -> List[float]:
    thread_latencies: List[float] = []
    with connect_db(config) as conn:
        with conn.cursor() as cursor:
            for _ in range(iterations):
                latency_ms, _ = run_once(cursor, sql, params)
                thread_latencies.append(latency_ms)
    return thread_latencies


def benchmark_concurrent(
    config: DBConfig,
    query_name: str,
    sql: str,
    params: Tuple[Any, ...],
    concurrency: int,
    iterations_per_worker: int,
) -> Dict[str, Any]:
    started = time.perf_counter()
    all_latencies: List[float] = []
    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        futures = [
            pool.submit(_worker_task, config, sql, params, iterations_per_worker)
            for _ in range(concurrency)
        ]
        for future in futures:
            all_latencies.extend(future.result())
    elapsed = time.perf_counter() - started
    total_requests = concurrency * iterations_per_worker
    return {
        "query_name": query_name,
        "concurrency": concurrency,
        "total_requests": total_requests,
        "avg_ms": round(statistics.mean(all_latencies), 3),
        "p50_ms": round(percentile(all_latencies, 0.50), 3),
        "p95_ms": round(percentile(all_latencies, 0.95), 3),
        "p99_ms": round(percentile(all_latencies, 0.99), 3),
        "qps": round(total_requests / elapsed, 3) if elapsed > 0 else 0.0,
        "elapsed_s": round(elapsed, 3),
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Benchmark key CityPulse SQL queries.")
    parser.add_argument("--scenario", choices=("core",), default="core")
    parser.add_argument("--warmup", type=int, default=20)
    parser.add_argument("--iterations", type=int, default=200)
    parser.add_argument("--concurrency", type=int, nargs="*", default=[1, 8, 32])
    parser.add_argument("--concurrent-iterations", type=int, default=50)
    parser.add_argument(
        "--queries",
        nargs="*",
        help="Optional query names to run, e.g. Q1_route_homepage Q3_route_detail_poi Q4_route_reviews",
    )
    parser.add_argument("--output-prefix", default="core_benchmark")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    config = load_config()
    output_dir = ensure_output_dir()
    params = pick_parameters(config)
    queries = query_definitions(params)
    if args.queries:
        selected = {item.strip() for item in args.queries if item.strip()}
        queries = {name: payload for name, payload in queries.items() if name in selected}
        if not queries:
            raise SystemExit("No valid queries selected.")
    stamp = time.strftime("%Y%m%d_%H%M%S")

    results = {"generated_at": stamp, "params": params, "single": [], "concurrent": []}
    for query_name, payload in queries.items():
        single = benchmark_single_query(
            config=config,
            query_name=query_name,
            sql=payload["sql"],
            params=payload["params"],
            warmup_runs=args.warmup,
            iterations=args.iterations,
        )
        results["single"].append(single)
        for concurrency in args.concurrency:
            concurrent = benchmark_concurrent(
                config=config,
                query_name=query_name,
                sql=payload["sql"],
                params=payload["params"],
                concurrency=concurrency,
                iterations_per_worker=args.concurrent_iterations,
            )
            results["concurrent"].append(concurrent)
        print(
            f"[bench] {query_name} avg={single['avg_ms']}ms p95={single['p95_ms']}ms "
            f"qps={single['qps']}"
        )

    json_path = output_dir / f"{args.output_prefix}_{stamp}.json"
    md_path = output_dir / f"{args.output_prefix}_{stamp}.md"
    json_path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = ["# Benchmark Result", "", f"- generated_at: `{stamp}`", ""]
    lines.append("## Single Query")
    lines.append("")
    lines.append("| Query | Avg ms | P50 ms | P95 ms | P99 ms | QPS | Rows |")
    lines.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: |")
    for item in results["single"]:
        lines.append(
            f"| {item['query_name']} | {item['avg_ms']} | {item['p50_ms']} | "
            f"{item['p95_ms']} | {item['p99_ms']} | {item['qps']} | {item['avg_rows_returned']} |"
        )
    lines.append("")
    lines.append("## Concurrent")
    lines.append("")
    lines.append("| Query | Concurrency | Avg ms | P95 ms | P99 ms | QPS | Elapsed s |")
    lines.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: |")
    for item in results["concurrent"]:
        lines.append(
            f"| {item['query_name']} | {item['concurrency']} | {item['avg_ms']} | "
            f"{item['p95_ms']} | {item['p99_ms']} | {item['qps']} | {item['elapsed_s']} |"
        )
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"[output] {json_path}")
    print(f"[output] {md_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
