#!/usr/bin/env python
"""
Run indexed vs ignored-index comparison for key queries.

Usage:
    D:\06_envs\db_env\python.exe scripts\benchmark_index_comparison.py --iterations 200
"""

from __future__ import annotations

import argparse
import json
import os
import statistics
import time
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

import pymysql
from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_ENV = PROJECT_ROOT / "backend" / ".env"
OUTPUT_ROOT = PROJECT_ROOT / "outputs" / "benchmarks"


def load_db_params() -> Dict[str, Any]:
    load_dotenv(BACKEND_ENV)
    return {
        "host": os.getenv("DB_HOST", "127.0.0.1"),
        "port": int(os.getenv("DB_PORT", "3306")),
        "user": os.getenv("DB_USER", "root"),
        "password": os.getenv("DB_PASSWORD", ""),
        "database": os.getenv("DB_NAME", "CityPulse"),
        "charset": os.getenv("DB_CHARSET", "utf8mb4"),
        "autocommit": True,
        "cursorclass": pymysql.cursors.DictCursor,
    }


def connect_db():
    return pymysql.connect(**load_db_params())


def percentile(values: Sequence[float], pct: float) -> float:
    values = sorted(values)
    if not values:
        return 0.0
    if len(values) == 1:
        return values[0]
    pos = (len(values) - 1) * pct
    low = int(pos)
    high = min(low + 1, len(values) - 1)
    w = pos - low
    return values[low] * (1 - w) + values[high] * w


def pick_ids() -> Dict[str, int]:
    with connect_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT `city_id`
                FROM `Route`
                WHERE `status` = 'published'
                GROUP BY `city_id`
                ORDER BY COUNT(*) DESC, `city_id`
                LIMIT 1
                """
            )
            city_id = cursor.fetchone()["city_id"]

            cursor.execute(
                """
                SELECT `route_id`
                FROM `Route`
                WHERE `status` = 'published'
                ORDER BY `route_id`
                LIMIT 1
                """
            )
            route_id = cursor.fetchone()["route_id"]

            cursor.execute(
                """
                SELECT `route_id`
                FROM `Review`
                GROUP BY `route_id`
                ORDER BY COUNT(*) DESC, `route_id`
                LIMIT 1
                """
            )
            review_route_id = cursor.fetchone()["route_id"]
    return {"city_id": city_id, "route_id": route_id, "review_route_id": review_route_id}


def bench(cursor, sql: str, params: Tuple[Any, ...], warmup: int, iterations: int) -> Dict[str, Any]:
    for _ in range(warmup):
        cursor.execute(sql, params)
        cursor.fetchall()
    latencies: List[float] = []
    for _ in range(iterations):
        start_ns = time.perf_counter_ns()
        cursor.execute(sql, params)
        cursor.fetchall()
        latencies.append((time.perf_counter_ns() - start_ns) / 1_000_000)
    cursor.execute("EXPLAIN " + sql, params)
    explain_rows = cursor.fetchall()
    return {
        "avg_ms": round(statistics.mean(latencies), 3),
        "p50_ms": round(percentile(latencies, 0.50), 3),
        "p95_ms": round(percentile(latencies, 0.95), 3),
        "p99_ms": round(percentile(latencies, 0.99), 3),
        "explain": explain_rows,
    }


def scenarios(ids: Dict[str, int]) -> List[Dict[str, Any]]:
    return [
        {
            "name": "route_by_city_status",
            "indexed_sql": """
                SELECT `route_id`, `route_name`, `estimated_duration`
                FROM `Route`
                WHERE `city_id` = %s
                  AND `status` = 'published'
                ORDER BY `create_time` DESC
                LIMIT 20
            """,
            "noindex_sql": """
                SELECT `route_id`, `route_name`, `estimated_duration`
                FROM `Route` IGNORE INDEX (`idx_route_city_status`)
                WHERE `city_id` = %s
                  AND `status` = 'published'
                ORDER BY `create_time` DESC
                LIMIT 20
            """,
            "params": (ids["city_id"],),
        },
        {
            "name": "route_poi_sequence",
            "indexed_sql": """
                SELECT rp.`sequence_order`, rp.`poi_id`
                FROM `Route_POI` rp
                WHERE rp.`route_id` = %s
                ORDER BY rp.`sequence_order`
            """,
            "noindex_sql": """
                SELECT rp.`sequence_order`, rp.`poi_id`
                FROM `Route_POI` rp IGNORE INDEX (`idx_route_poi_route_order`)
                WHERE rp.`route_id` = %s
                ORDER BY rp.`sequence_order`
            """,
            "params": (ids["route_id"],),
        },
        {
            "name": "route_reviews",
            "indexed_sql": """
                SELECT `review_id`, `rating`, `review_time`
                FROM `Review`
                WHERE `route_id` = %s
                ORDER BY `review_time` DESC
                LIMIT 50
            """,
            "noindex_sql": """
                SELECT `review_id`, `rating`, `review_time`
                FROM `Review` IGNORE INDEX (`idx_review_route_time`)
                WHERE `route_id` = %s
                ORDER BY `review_time` DESC
                LIMIT 50
            """,
            "params": (ids["review_route_id"],),
        },
    ]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Compare indexed and ignored-index SQL performance.")
    parser.add_argument("--warmup", type=int, default=20)
    parser.add_argument("--iterations", type=int, default=200)
    parser.add_argument("--output-prefix", default="index_comparison")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    output_dir = OUTPUT_ROOT
    output_dir.mkdir(parents=True, exist_ok=True)
    ids = pick_ids()
    results = {"generated_at": time.strftime("%Y%m%d_%H%M%S"), "ids": ids, "comparisons": []}

    with connect_db() as conn:
        with conn.cursor() as cursor:
            for item in scenarios(ids):
                indexed = bench(cursor, item["indexed_sql"], item["params"], args.warmup, args.iterations)
                noindex = bench(cursor, item["noindex_sql"], item["params"], args.warmup, args.iterations)
                ratio = round(noindex["avg_ms"] / indexed["avg_ms"], 3) if indexed["avg_ms"] else None
                results["comparisons"].append(
                    {
                        "name": item["name"],
                        "indexed": indexed,
                        "noindex": noindex,
                        "slowdown_ratio": ratio,
                    }
                )
                print(
                    f"[compare] {item['name']} indexed={indexed['avg_ms']}ms "
                    f"ignored={noindex['avg_ms']}ms ratio={ratio}"
                )

    stamp = results["generated_at"]
    json_path = output_dir / f"{args.output_prefix}_{stamp}.json"
    md_path = output_dir / f"{args.output_prefix}_{stamp}.md"
    json_path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = ["# Index Comparison", "", f"- generated_at: `{stamp}`", ""]
    lines.append("| Scenario | Indexed Avg ms | Ignored Avg ms | Slowdown Ratio | Indexed P95 | Ignored P95 |")
    lines.append("| --- | ---: | ---: | ---: | ---: | ---: |")
    for comp in results["comparisons"]:
        lines.append(
            f"| {comp['name']} | {comp['indexed']['avg_ms']} | {comp['noindex']['avg_ms']} | "
            f"{comp['slowdown_ratio']} | {comp['indexed']['p95_ms']} | {comp['noindex']['p95_ms']} |"
        )
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"[output] {json_path}")
    print(f"[output] {md_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
