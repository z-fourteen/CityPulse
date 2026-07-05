#!/usr/bin/env python
"""
Benchmark CityPulse homepage and keyword-search SQL paths.

Usage:
    D:\06_envs\db_env\python.exe scripts\benchmark_search.py --iterations 80
"""

from __future__ import annotations

import argparse
import json
import os
import statistics
import time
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


def fetch_one(cursor, sql: str, params: Tuple[Any, ...] = ()):
    cursor.execute(sql, params)
    return cursor.fetchone()


def pick_keywords(config: DBConfig) -> Dict[str, Any]:
    with connect_db(config) as conn:
        with conn.cursor() as cursor:
            city = fetch_one(
                cursor,
                """
                SELECT c.`city_id`, c.`city_name`
                FROM `City` c
                JOIN `Route` r ON c.`city_id` = r.`city_id`
                WHERE r.`status` = 'published'
                GROUP BY c.`city_id`, c.`city_name`
                ORDER BY COUNT(*) DESC, c.`city_id`
                LIMIT 1
                """,
            )
            theme = fetch_one(
                cursor,
                """
                SELECT t.`theme_id`, t.`theme_name`
                FROM `Theme` t
                JOIN `Route` r ON t.`theme_id` = r.`theme_id`
                WHERE r.`status` = 'published'
                GROUP BY t.`theme_id`, t.`theme_name`
                ORDER BY COUNT(*) DESC, t.`theme_id`
                LIMIT 1
                """,
            )
            route = fetch_one(
                cursor,
                """
                SELECT `route_name`
                FROM `Route`
                WHERE `status` = 'published'
                  AND CHAR_LENGTH(`route_name`) >= 2
                ORDER BY `route_id`
                LIMIT 1
                """,
            )
            poi = fetch_one(
                cursor,
                """
                SELECT p.`poi_name`
                FROM `Route_POI` rp
                JOIN `Route` r ON rp.`route_id` = r.`route_id`
                JOIN `POI` p ON rp.`poi_id` = p.`poi_id`
                WHERE r.`status` = 'published'
                  AND CHAR_LENGTH(p.`poi_name`) >= 2
                GROUP BY p.`poi_id`, p.`poi_name`
                ORDER BY COUNT(*) DESC, p.`poi_id`
                LIMIT 1
                """,
            )
    if not city or not theme or not route or not poi:
        raise RuntimeError("Not enough published route data to benchmark search.")
    return {
        "city_id": city["city_id"],
        "city_keyword": city["city_name"],
        "theme_id": theme["theme_id"],
        "theme_keyword": theme["theme_name"],
        "route_keyword": route["route_name"],
        "poi_keyword": poi["poi_name"],
    }


def query_definitions(keywords: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    route_search_sql = """
        SELECT
            r.`route_id`,
            r.`route_name`,
            COALESCE(t.`theme_name`, r.`requested_theme_name`, '') AS `theme_name`,
            c.`city_name`,
            r.`description`,
            r.`cover_image_url`,
            r.`total_distance`,
            r.`estimated_duration`,
            COALESCE(rs.`avg_rating`, 0) AS `avg_rating`,
            COALESCE(rs.`popularity_score`, 0) AS `popularity_score`
        FROM `Route` r
        LEFT JOIN `Theme` t ON r.`theme_id` = t.`theme_id`
        JOIN `City` c ON r.`city_id` = c.`city_id`
        LEFT JOIN `Route_Stats_Cache` rs ON r.`route_id` = rs.`route_id`
        WHERE r.`status` = 'published'
          AND (
              r.`route_name` LIKE %s
              OR r.`description` LIKE %s
              OR c.`city_name` LIKE %s
              OR t.`theme_name` LIKE %s
              OR r.`requested_theme_name` LIKE %s
          )
        ORDER BY
            CASE
                WHEN r.`route_name` LIKE %s THEN 0
                WHEN c.`city_name` LIKE %s THEN 1
                WHEN COALESCE(t.`theme_name`, r.`requested_theme_name`, '') LIKE %s THEN 2
                ELSE 3
            END,
            r.`update_time` DESC,
            r.`route_id` DESC
        LIMIT 20
    """
    poi_search_sql = """
        SELECT
            r.`route_id`,
            r.`route_name`,
            COALESCE(t.`theme_name`, r.`requested_theme_name`, '') AS `theme_name`,
            c.`city_name`,
            r.`description`,
            r.`cover_image_url`,
            r.`total_distance`,
            r.`estimated_duration`,
            COALESCE(rs.`avg_rating`, 0) AS `avg_rating`,
            COALESCE(rs.`popularity_score`, 0) AS `popularity_score`
        FROM `Route_POI` rp
        JOIN `POI` p ON rp.`poi_id` = p.`poi_id`
        JOIN `Route` r ON rp.`route_id` = r.`route_id`
        LEFT JOIN `Theme` t ON r.`theme_id` = t.`theme_id`
        JOIN `City` c ON r.`city_id` = c.`city_id`
        LEFT JOIN `Route_Stats_Cache` rs ON r.`route_id` = rs.`route_id`
        WHERE r.`status` = 'published'
          AND p.`poi_name` LIKE %s
        ORDER BY
            rs.`popularity_score` DESC,
            r.`update_time` DESC,
            r.`route_id` DESC
        LIMIT 20
    """

    def like_params(keyword: str) -> Tuple[str, ...]:
        value = f"%{keyword}%"
        return (value, value, value, value, value, value, value, value)

    return {
        "homepage_updated_cache": {
            "sql": """
                SELECT
                    r.`route_id`,
                    r.`route_name`,
                    t.`theme_name`,
                    c.`city_name`,
                    r.`total_distance`,
                    r.`estimated_duration`
                FROM `Route` r
                JOIN `Theme` t ON r.`theme_id` = t.`theme_id`
                JOIN `City` c ON r.`city_id` = c.`city_id`
                WHERE r.`status` = 'published'
                ORDER BY r.`update_time` DESC, r.`create_time` DESC, r.`route_id` DESC
                LIMIT 20
            """,
            "params": (),
            "keyword": "",
        },
        "search_city_keyword": {
            "sql": route_search_sql,
            "params": like_params(keywords["city_keyword"]),
            "keyword": keywords["city_keyword"],
        },
        "search_theme_keyword": {
            "sql": route_search_sql,
            "params": like_params(keywords["theme_keyword"]),
            "keyword": keywords["theme_keyword"],
        },
        "search_route_keyword": {
            "sql": route_search_sql,
            "params": like_params(keywords["route_keyword"]),
            "keyword": keywords["route_keyword"],
        },
        "search_poi_keyword": {
            "sql": poi_search_sql,
            "params": (f"%{keywords['poi_keyword']}%",),
            "keyword": keywords["poi_keyword"],
        },
    }


def warmup(cursor, sql: str, params: Tuple[Any, ...], runs: int) -> None:
    for _ in range(runs):
        cursor.execute(sql, params)
        cursor.fetchall()


def run_once(cursor, sql: str, params: Tuple[Any, ...]) -> Tuple[float, int]:
    started = time.perf_counter_ns()
    cursor.execute(sql, params)
    rows = cursor.fetchall()
    elapsed_ms = (time.perf_counter_ns() - started) / 1_000_000
    return elapsed_ms, len(rows)


def benchmark_query(
    config: DBConfig,
    query_name: str,
    payload: Dict[str, Any],
    warmup_runs: int,
    iterations: int,
) -> Dict[str, Any]:
    latencies: List[float] = []
    row_counts: List[int] = []
    sql = payload["sql"]
    params = payload["params"]
    with connect_db(config) as conn:
        with conn.cursor() as cursor:
            warmup(cursor, sql, params, warmup_runs)
            for _ in range(iterations):
                elapsed_ms, row_count = run_once(cursor, sql, params)
                latencies.append(elapsed_ms)
                row_counts.append(row_count)
            cursor.execute("EXPLAIN " + sql, params)
            explain_rows = cursor.fetchall()

    return {
        "query_name": query_name,
        "keyword": payload.get("keyword", ""),
        "iterations": iterations,
        "avg_ms": round(statistics.mean(latencies), 3),
        "p50_ms": round(percentile(latencies, 0.50), 3),
        "p95_ms": round(percentile(latencies, 0.95), 3),
        "p99_ms": round(percentile(latencies, 0.99), 3),
        "rows": round(statistics.mean(row_counts), 2),
        "explain": explain_rows,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Benchmark CityPulse keyword search SQL.")
    parser.add_argument("--warmup", type=int, default=5)
    parser.add_argument("--iterations", type=int, default=80)
    parser.add_argument("--output-prefix", default="search_benchmark")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    config = load_config()
    OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)

    keywords = pick_keywords(config)
    queries = query_definitions(keywords)
    results = {
        "generated_at": time.strftime("%Y%m%d_%H%M%S"),
        "keywords": keywords,
        "single": [],
    }
    for query_name, payload in queries.items():
        item = benchmark_query(
            config=config,
            query_name=query_name,
            payload=payload,
            warmup_runs=args.warmup,
            iterations=args.iterations,
        )
        results["single"].append(item)
        print(
            f"[bench] {query_name} keyword={item['keyword']} "
            f"avg={item['avg_ms']}ms p95={item['p95_ms']}ms rows={item['rows']}"
        )

    stamp = results["generated_at"]
    json_path = OUTPUT_ROOT / f"{args.output_prefix}_{stamp}.json"
    md_path = OUTPUT_ROOT / f"{args.output_prefix}_{stamp}.md"
    json_path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = ["# Search Benchmark", "", f"- generated_at: `{stamp}`", ""]
    lines.append("## Keywords")
    lines.append("")
    for key, value in keywords.items():
        lines.append(f"- `{key}`: `{value}`")
    lines.append("")
    lines.append("## Single Query")
    lines.append("")
    lines.append("| Query | Keyword | Avg ms | P50 ms | P95 ms | P99 ms | Rows |")
    lines.append("| --- | --- | ---: | ---: | ---: | ---: | ---: |")
    for item in results["single"]:
        lines.append(
            f"| {item['query_name']} | {item['keyword']} | {item['avg_ms']} | "
            f"{item['p50_ms']} | {item['p95_ms']} | {item['p99_ms']} | {item['rows']} |"
        )
    lines.append("")
    lines.append("## Notes")
    lines.append("")
    lines.append("- `homepage_updated_cache` is the normal homepage path without keyword search.")
    lines.append("- Search queries use `Route_Stats_Cache`, not the dynamic `Route_Stats` view.")
    lines.append("- `LIKE '%keyword%'` is intentionally kept for course-scope simplicity; FULLTEXT/ngram is a future extension.")
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"[output] {json_path}")
    print(f"[output] {md_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
