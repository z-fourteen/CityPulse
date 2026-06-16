#!/usr/bin/env python
"""
Industrial-scale benchmark data generator for CityPulse / CITYWALK.

Usage examples:

    conda activate db_env
    python scripts\\generate_benchmark_data.py --profile thesis_demo --import-method none
    python scripts\\generate_benchmark_data.py --profile thesis_demo --import-method executemany
    python scripts\\generate_benchmark_data.py --profile stress --import-method load-data
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import math
import os
import random
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Iterable, List, Sequence, Tuple
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import urlopen

try:
    import pymysql
except ImportError as exc:  # pragma: no cover - runtime dependency
    raise SystemExit(
        "Missing dependency: pymysql. Run `conda activate db_env` and `pip install pymysql`."
    ) from exc

try:
    from faker import Faker
except ImportError as exc:  # pragma: no cover - runtime dependency
    raise SystemExit(
        "Missing dependency: faker. Run `conda activate db_env` and `pip install faker`."
    ) from exc

try:
    from dotenv import load_dotenv
except ImportError as exc:  # pragma: no cover - runtime dependency
    raise SystemExit(
        "Missing dependency: python-dotenv. Run `conda activate db_env` and `pip install python-dotenv`."
    ) from exc


PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_ENV = PROJECT_ROOT / "backend" / ".env"
OUTPUT_ROOT = PROJECT_ROOT / "outputs" / "generated_data"
PASSWORD_ALGORITHM = "pbkdf2_sha256"
PASSWORD_ITERATIONS = 120_000
FAKER = Faker("zh_CN")

USER_ROLES = ("user", "user", "user", "user", "user", "admin")
ROUTE_STATUS = ("published", "published", "published", "published", "draft", "pending")
AVATAR_POOL = [None] + [f"/image/avatars/user_{idx}.jpg" for idx in range(1, 21)]
POI_IMAGE_POOL = [f"/image/pois/poi_{idx}.jpg" for idx in range(1, 41)]
ROUTE_IMAGE_POOL = [f"/image/routes/route_{idx}.jpg" for idx in range(1, 41)]
OPENING_HOURS_POOL = (
    "全天开放",
    "08:30-17:30",
    "09:00-18:00",
    "10:00-22:00",
    "外观全天可见",
)

CULTURE_WORDS = ("记忆", "文脉", "旧城", "百年", "街巷", "历史", "风物")
ECO_WORDS = ("湖畔", "绿荫", "梧桐", "滨水", "花园", "慢行", "林荫")
STYLE_WORDS = ("创意", "烟火", "市集", "光影", "漫步", "生活", "发现")
ROUTE_NAME_SUFFIX = ("漫步线", "CityWalk", "人文线", "轻徒步", "探索线", "半日线")
ROUTE_DETAIL_TIPS = (
    "建议避开周末高峰时段。",
    "适合上午出发，下午收尾。",
    "建议穿舒适步行鞋，沿途可补水休息。",
    "可结合地图导航与实地街区探索。",
)
REVIEW_TEMPLATES = (
    "路线顺序清晰，适合第一次来这座城市的人。",
    "POI 之间衔接自然，步行体验不错。",
    "文化信息比较完整，适合做城市观察。",
    "整体节奏舒服，适合半日到一日漫游。",
    "路线主题明确，但高峰期个别点位会拥挤。",
)
DISTRICT_HINTS = ("中心城区", "老城片区", "科创片区", "滨湖片区", "高校片区", "运河片区")

PROFILE_PRESETS = {
    "baseline": {
        "users": 10_000,
        "pois": 8_000,
        "routes": 3_000,
        "reviews": 30_000,
        "collections": 40_000,
        "view_logs": 300_000,
    },
    "thesis_demo": {
        "users": 100_000,
        "pois": 50_000,
        "routes": 20_000,
        "reviews": 200_000,
        "collections": 300_000,
        "view_logs": 3_000_000,
    },
    "stress": {
        "users": 300_000,
        "pois": 150_000,
        "routes": 60_000,
        "reviews": 800_000,
        "collections": 1_200_000,
        "view_logs": 10_000_000,
    },
}

CSV_TABLE_ORDER = (
    "User",
    "POI",
    "POI_Detail",
    "Route",
    "Route_Detail",
    "Route_POI",
    "Review",
    "User_Collection",
    "Route_View_Log",
)


@dataclass(frozen=True)
class DBConfig:
    host: str
    port: int
    user: str
    password: str
    database: str
    charset: str
    amap_service_key: str


@dataclass(frozen=True)
class CityInfo:
    city_id: int
    city_name: str
    province: str
    latitude: float
    longitude: float
    region: str | None = None


@dataclass(frozen=True)
class CategoryInfo:
    category_id: int
    category_name: str


@dataclass(frozen=True)
class ThemeInfo:
    theme_id: int
    theme_name: str


def load_config() -> DBConfig:
    load_dotenv(BACKEND_ENV)
    return DBConfig(
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "CityPulse"),
        charset=os.getenv("DB_CHARSET", "utf8mb4"),
        amap_service_key=os.getenv("AMAP_WEB_SERVICE_KEY", "").strip(),
    )


def connect_db(config: DBConfig, local_infile: bool = False):
    return pymysql.connect(
        host=config.host,
        port=config.port,
        user=config.user,
        password=config.password,
        database=config.database,
        charset=config.charset,
        autocommit=False,
        local_infile=local_infile,
        cursorclass=pymysql.cursors.DictCursor,
    )


def fetch_dimensions(config: DBConfig) -> Tuple[List[CityInfo], List[CategoryInfo], List[ThemeInfo], Dict[str, int]]:
    with connect_db(config) as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT `city_id`, `city_name`, `province`, `region`, `latitude`, `longitude`
                FROM `City`
                ORDER BY `city_id`
                """
            )
            cities = [
                CityInfo(
                    city_id=row["city_id"],
                    city_name=row["city_name"],
                    province=row["province"],
                    region=row["region"],
                    latitude=float(row["latitude"]),
                    longitude=float(row["longitude"]),
                )
                for row in cursor.fetchall()
            ]

            cursor.execute(
                """
                SELECT `category_id`, `category_name`
                FROM `Category`
                ORDER BY `category_id`
                """
            )
            categories = [
                CategoryInfo(category_id=row["category_id"], category_name=row["category_name"])
                for row in cursor.fetchall()
            ]

            cursor.execute(
                """
                SELECT `theme_id`, `theme_name`
                FROM `Theme`
                ORDER BY `theme_id`
                """
            )
            themes = [ThemeInfo(theme_id=row["theme_id"], theme_name=row["theme_name"]) for row in cursor.fetchall()]

            max_ids = {}
            for table_name, column_name in (
                ("User", "user_id"),
                ("POI", "poi_id"),
                ("Route", "route_id"),
                ("Route_POI", "route_poi_id"),
                ("Review", "review_id"),
                ("User_Collection", "collection_id"),
                ("Route_View_Log", "view_id"),
            ):
                cursor.execute(f"SELECT COALESCE(MAX(`{column_name}`), 0) AS max_id FROM `{table_name}`")
                max_ids[table_name] = int(cursor.fetchone()["max_id"])

    if not cities or not categories or not themes:
        raise RuntimeError("Dimension tables City / Category / Theme must contain seed data before generation.")
    return cities, categories, themes, max_ids


def hash_password(password: str) -> str:
    salt = os.urandom(16).hex()
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        PASSWORD_ITERATIONS,
    ).hex()
    return f"{PASSWORD_ALGORITHM}${PASSWORD_ITERATIONS}${salt}${digest}"


def slugify_name(name: str, suffix: int) -> str:
    compact = "".join(ch for ch in name if ch.isalnum()) or "user"
    return f"u_{compact[:8]}_{suffix}"


def choose_city_ids(cities: Sequence[CityInfo], city_ids_arg: str | None) -> List[int]:
    if not city_ids_arg:
        return [city.city_id for city in cities]
    selected = {int(item.strip()) for item in city_ids_arg.split(",") if item.strip()}
    return [city.city_id for city in cities if city.city_id in selected]


def random_point_near(city: CityInfo) -> Tuple[float, float]:
    radius_km = random.uniform(0.8, 12.0)
    bearing = random.uniform(0, 2 * math.pi)
    delta_lat = (radius_km / 111.0) * math.cos(bearing)
    cos_lat = max(0.2, math.cos(math.radians(city.latitude)))
    delta_lon = (radius_km / (111.0 * cos_lat)) * math.sin(bearing)
    return round(city.latitude + delta_lat, 8), round(city.longitude + delta_lon, 8)


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlon / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return radius * c


def estimate_walk_segment(origin: Tuple[float, float], dest: Tuple[float, float]) -> Tuple[float, int]:
    direct = haversine_km(origin[0], origin[1], dest[0], dest[1])
    actual = max(0.2, direct * random.uniform(1.18, 1.35))
    minutes = max(4, int(actual / random.uniform(4.2, 4.8) * 60))
    return round(actual, 2), minutes


def amap_walk_segment(
    config: DBConfig,
    origin: Tuple[float, float],
    dest: Tuple[float, float],
    timeout_seconds: int = 8,
) -> Tuple[float, int] | None:
    if not config.amap_service_key:
        return None
    params = urlencode(
        {
            "key": config.amap_service_key,
            "origin": f"{origin[1]},{origin[0]}",
            "destination": f"{dest[1]},{dest[0]}",
        }
    )
    url = f"https://restapi.amap.com/v3/direction/walking?{params}"
    try:
        with urlopen(url, timeout=timeout_seconds) as response:
            payload = response.read().decode("utf-8", errors="replace")
    except (TimeoutError, URLError):
        return None

    if '"status":"1"' not in payload or '"route"' not in payload:
        return None

    try:
        distance_marker = '"distance":"'
        duration_marker = '"duration":"'
        distance_start = payload.index(distance_marker) + len(distance_marker)
        distance_end = payload.index('"', distance_start)
        duration_start = payload.index(duration_marker) + len(duration_marker)
        duration_end = payload.index('"', duration_start)
        distance_km = round(float(payload[distance_start:distance_end]) / 1000, 2)
        minutes = max(1, int(round(float(payload[duration_start:duration_end]) / 60)))
        return distance_km, minutes
    except (ValueError, IndexError):
        return None


def build_output_dir(profile_name: str) -> Path:
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = OUTPUT_ROOT / f"{profile_name}_{stamp}"
    path.mkdir(parents=True, exist_ok=True)
    return path


def write_csv(path: Path, header: Sequence[str], rows: Iterable[Sequence[object]]) -> int:
    count = 0
    with path.open("w", encoding="utf-8", newline="") as fp:
        writer = csv.writer(fp)
        writer.writerow(header)
        for row in rows:
            writer.writerow(row)
            count += 1
    return count


def random_timestamp(start: datetime, end: datetime) -> datetime:
    delta_seconds = int((end - start).total_seconds())
    return start + timedelta(seconds=random.randint(0, max(1, delta_seconds)))


def build_poi_name(city_name: str, category_name: str) -> str:
    prefix = random.choice((city_name, FAKER.street_name()[:4], random.choice(DISTRICT_HINTS)))
    middle_pool = CULTURE_WORDS + ECO_WORDS + STYLE_WORDS
    return f"{prefix}{random.choice(middle_pool)}{category_name}"


def build_route_name(city_name: str, theme_name: str) -> str:
    left = random.choice((city_name, random.choice(DISTRICT_HINTS), random.choice(CULTURE_WORDS + ECO_WORDS)))
    return f"{left}{theme_name}{random.choice(ROUTE_NAME_SUFFIX)}"


def build_route_description(city_name: str, theme_name: str) -> str:
    return f"围绕{city_name}的{theme_name}主题设计，适合步行探索城市空间、街区文化与公共生活。"


def build_route_detail_text(route_name: str, city_name: str) -> Tuple[str, str, str]:
    detail = f"{route_name}以{city_name}核心街区为主要观察对象，串联地标、街巷与公共空间，强调步行过程中的连续体验。"
    background = f"{city_name}在城市更新、街区文化与公共空间塑造方面具有较强代表性，因此适合构建 CityWalk 主题路线。"
    tips = random.choice(ROUTE_DETAIL_TIPS)
    return detail, background, tips


def generate_users(
    count: int,
    start_id: int,
) -> List[Tuple[object, ...]]:
    rows = []
    base_register = datetime(2024, 1, 1, 8, 0, 0)
    now = datetime.now()
    for idx in range(count):
        user_id = start_id + idx + 1
        person_name = FAKER.name()
        username = slugify_name(person_name, user_id)
        register_time = random_timestamp(base_register, now - timedelta(days=1))
        last_login = random_timestamp(register_time, now)
        second_digit = str(3 + (user_id % 7))
        phone_number = "1" + second_digit + f"{user_id:09d}"[-9:]
        rows.append(
            (
                user_id,
                username,
                hash_password("123456"),
                phone_number,
                random.choice(AVATAR_POOL),
                random.choice(USER_ROLES),
                register_time.strftime("%Y-%m-%d %H:%M:%S"),
                last_login.strftime("%Y-%m-%d %H:%M:%S"),
            )
        )
    return rows


def generate_pois(
    count: int,
    start_id: int,
    city_map: Dict[int, CityInfo],
    category_pool: Sequence[CategoryInfo],
    allowed_city_ids: Sequence[int],
) -> Tuple[List[Tuple[object, ...]], List[Tuple[object, ...]], Dict[int, List[Dict[str, object]]]]:
    poi_rows: List[Tuple[object, ...]] = []
    detail_rows: List[Tuple[object, ...]] = []
    poi_by_city: Dict[int, List[Dict[str, object]]] = {city_id: [] for city_id in allowed_city_ids}
    category_lookup = {item.category_id: item.category_name for item in category_pool}
    for idx in range(count):
        poi_id = start_id + idx + 1
        city_id = random.choice(list(allowed_city_ids))
        city = city_map[city_id]
        category = random.choice(category_pool)
        lat, lon = random_point_near(city)
        poi_name = build_poi_name(city.city_name, category.category_name)
        address = f"{city.city_name}{FAKER.street_name()}{random.randint(1, 999)}号"
        description = f"{poi_name}是{city.city_name}较具代表性的{category_lookup[category.category_id]}点位，适合纳入城市漫游路线。"
        poi_rows.append(
            (
                poi_id,
                poi_name,
                category.category_id,
                city_id,
                address,
                lat,
                lon,
                description,
                random.choice(POI_IMAGE_POOL),
            )
        )
        detail_rows.append(
            (
                poi_id,
                f"{poi_name}承载了该城市街区生活、空间记忆与地方文化的复合叙事。",
                "建议搭配周边街区步行观察，体验更完整。",
                random.choice(OPENING_HOURS_POOL),
            )
        )
        poi_by_city[city_id].append(
            {
                "poi_id": poi_id,
                "poi_name": poi_name,
                "category_id": category.category_id,
                "category_name": category.category_name,
                "latitude": lat,
                "longitude": lon,
            }
        )
    return poi_rows, detail_rows, poi_by_city


def nearest_neighbor_sequence(points: List[Dict[str, object]]) -> List[Dict[str, object]]:
    if not points:
        return []
    remaining = points[:]
    current = remaining.pop(random.randrange(len(remaining)))
    ordered = [current]
    while remaining:
        current_lat = float(current["latitude"])
        current_lon = float(current["longitude"])
        next_index = min(
            range(len(remaining)),
            key=lambda idx: haversine_km(
                current_lat,
                current_lon,
                float(remaining[idx]["latitude"]),
                float(remaining[idx]["longitude"]),
            ),
        )
        current = remaining.pop(next_index)
        ordered.append(current)
    return ordered


def generate_routes(
    count: int,
    start_route_id: int,
    start_route_poi_id: int,
    city_map: Dict[int, CityInfo],
    theme_pool: Sequence[ThemeInfo],
    creator_ids: Sequence[int],
    poi_by_city: Dict[int, List[Dict[str, object]]],
    config: DBConfig,
    use_amap_ratio: float,
) -> Tuple[
    List[Tuple[object, ...]],
    List[Tuple[object, ...]],
    List[Tuple[object, ...]],
    List[int],
]:
    route_rows: List[Tuple[object, ...]] = []
    detail_rows: List[Tuple[object, ...]] = []
    route_poi_rows: List[Tuple[object, ...]] = []
    published_route_ids: List[int] = []
    next_route_poi_id = start_route_poi_id + 1
    available_cities = [city_id for city_id, pois in poi_by_city.items() if len(pois) >= 4]
    if not available_cities:
        raise RuntimeError("Not enough POI data to generate routes.")

    for idx in range(count):
        route_id = start_route_id + idx + 1
        city_id = random.choice(available_cities)
        city = city_map[city_id]
        theme = random.choice(theme_pool)
        creator_id = random.choice(creator_ids)
        status = random.choice(ROUTE_STATUS)
        route_name = build_route_name(city.city_name, theme.theme_name)
        route_description = build_route_description(city.city_name, theme.theme_name)
        detail, background, tips = build_route_detail_text(route_name, city.city_name)
        candidate_points = random.sample(poi_by_city[city_id], random.randint(4, min(10, len(poi_by_city[city_id]))))
        ordered_points = nearest_neighbor_sequence(candidate_points)

        if random.random() < 0.08:
            ordered_points.append(ordered_points[0])

        total_distance = 0.0
        total_duration = 0
        sequence_order = 1
        previous_point = None
        for point in ordered_points:
            if previous_point is None:
                segment_distance = 0.0
                segment_minutes = 0
            else:
                origin = (float(previous_point["latitude"]), float(previous_point["longitude"]))
                dest = (float(point["latitude"]), float(point["longitude"]))
                if use_amap_ratio > 0 and random.random() < use_amap_ratio:
                    amap_result = amap_walk_segment(config, origin, dest)
                else:
                    amap_result = None
                if amap_result is not None:
                    segment_distance, segment_minutes = amap_result
                else:
                    segment_distance, segment_minutes = estimate_walk_segment(origin, dest)
            total_distance += segment_distance
            total_duration += segment_minutes
            route_poi_rows.append(
                (
                    next_route_poi_id,
                    route_id,
                    point["poi_id"],
                    sequence_order,
                    round(segment_distance, 2),
                    segment_minutes,
                    f"第{sequence_order}站，适合观察{point['category_name']}类空间。",
                )
            )
            next_route_poi_id += 1
            sequence_order += 1
            previous_point = point

        create_time = random_timestamp(datetime(2024, 1, 1), datetime.now())
        update_time = random_timestamp(create_time, datetime.now())
        route_rows.append(
            (
                route_id,
                route_name,
                theme.theme_id,
                city_id,
                route_description,
                random.choice(ROUTE_IMAGE_POOL),
                creator_id,
                status,
                create_time.strftime("%Y-%m-%d %H:%M:%S"),
                update_time.strftime("%Y-%m-%d %H:%M:%S"),
                round(max(total_distance, 0.2), 2),
                max(total_duration, 20),
            )
        )
        detail_rows.append((route_id, detail, background, tips))
        if status == "published":
            published_route_ids.append(route_id)

    return route_rows, detail_rows, route_poi_rows, published_route_ids


def unique_pairs(
    pair_count: int,
    left_values: Sequence[int],
    right_values: Sequence[int],
) -> List[Tuple[int, int]]:
    pairs = set()
    max_possible = len(left_values) * len(right_values)
    target = min(pair_count, max_possible)
    while len(pairs) < target:
        pairs.add((random.choice(left_values), random.choice(right_values)))
    return list(pairs)


def generate_reviews(
    count: int,
    start_id: int,
    user_ids: Sequence[int],
    route_ids: Sequence[int],
) -> List[Tuple[object, ...]]:
    pairs = unique_pairs(count, user_ids, route_ids)
    rows = []
    for idx, (user_id, route_id) in enumerate(pairs, start=1):
        rating = round(random.uniform(3.2, 5.0), 1)
        review_time = random_timestamp(datetime(2024, 1, 1), datetime.now())
        rows.append(
            (
                start_id + idx,
                route_id,
                user_id,
                rating,
                random.choice(REVIEW_TEMPLATES),
                review_time.strftime("%Y-%m-%d %H:%M:%S"),
            )
        )
    return rows


def generate_collections(
    count: int,
    start_id: int,
    user_ids: Sequence[int],
    route_ids: Sequence[int],
) -> List[Tuple[object, ...]]:
    pairs = unique_pairs(count, user_ids, route_ids)
    rows = []
    for idx, (user_id, route_id) in enumerate(pairs, start=1):
        collect_time = random_timestamp(datetime(2024, 1, 1), datetime.now())
        rows.append((start_id + idx, user_id, route_id, collect_time.strftime("%Y-%m-%d %H:%M:%S")))
    return rows


def random_ip() -> str:
    return f"{random.randint(11, 223)}.{random.randint(0, 255)}.{random.randint(0, 255)}.{random.randint(1, 254)}"


def generate_view_logs(
    count: int,
    start_id: int,
    user_ids: Sequence[int],
    route_ids: Sequence[int],
) -> List[Tuple[object, ...]]:
    rows = []
    for idx in range(count):
        view_id = start_id + idx + 1
        route_id = random.choice(route_ids)
        user_id = random.choice(user_ids) if random.random() < 0.7 else None
        view_time = random_timestamp(datetime(2025, 1, 1), datetime.now())
        rows.append(
            (
                view_id,
                route_id,
                user_id,
                random_ip(),
                view_time.strftime("%Y-%m-%d %H:%M:%S"),
            )
        )
    return rows


def build_load_data_sql(output_dir: Path) -> str:
    mapping = {
        "User": (
            "`user_id`, `username`, `password`, `phone_number`, `avatar_url`, `role`, `register_time`, `last_login`"
        ),
        "POI": (
            "`poi_id`, `poi_name`, `category_id`, `city_id`, `address`, `latitude`, `longitude`, `description`, `image_url`"
        ),
        "POI_Detail": "`poi_id`, `cultural_story`, `visit_tips`, `opening_hours`",
        "Route": (
            "`route_id`, `route_name`, `theme_id`, `city_id`, `description`, `cover_image_url`, `creator_id`, `status`, `create_time`, `update_time`, `total_distance`, `estimated_duration`"
        ),
        "Route_Detail": "`route_id`, `detail_description`, `cultural_background`, `tips`",
        "Route_POI": (
            "`route_poi_id`, `route_id`, `poi_id`, `sequence_order`, `segment_distance`, `estimated_time`, `note`"
        ),
        "Review": "`review_id`, `route_id`, `user_id`, `rating`, `comment`, `review_time`",
        "User_Collection": "`collection_id`, `user_id`, `route_id`, `collect_time`",
        "Route_View_Log": "`view_id`, `route_id`, `user_id`, `ip_address`, `view_time`",
    }
    statements = ["SET FOREIGN_KEY_CHECKS = 0;"]
    for table_name in CSV_TABLE_ORDER:
        csv_path = (output_dir / f"{table_name}.csv").resolve().as_posix()
        statements.append(
            f"""
LOAD DATA LOCAL INFILE '{csv_path}'
INTO TABLE `{table_name}`
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ','
OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\\n'
IGNORE 1 LINES
({mapping[table_name]});
""".strip()
        )
    statements.append("SET FOREIGN_KEY_CHECKS = 1;")
    return "\n\n".join(statements) + "\n"


def insert_batches(conn, sql: str, rows: Sequence[Sequence[object]], batch_size: int) -> None:
    if not rows:
        return
    with conn.cursor() as cursor:
        for start in range(0, len(rows), batch_size):
            cursor.executemany(sql, rows[start : start + batch_size])


def import_with_executemany(config: DBConfig, dataset: Dict[str, List[Tuple[object, ...]]], batch_size: int) -> None:
    sql_map = {
        "User": """
            INSERT INTO `User`
            (`user_id`, `username`, `password`, `phone_number`, `avatar_url`, `role`, `register_time`, `last_login`)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """,
        "POI": """
            INSERT INTO `POI`
            (`poi_id`, `poi_name`, `category_id`, `city_id`, `address`, `latitude`, `longitude`, `description`, `image_url`)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """,
        "POI_Detail": """
            INSERT INTO `POI_Detail`
            (`poi_id`, `cultural_story`, `visit_tips`, `opening_hours`)
            VALUES (%s, %s, %s, %s)
        """,
        "Route": """
            INSERT INTO `Route`
            (`route_id`, `route_name`, `theme_id`, `city_id`, `description`, `cover_image_url`, `creator_id`, `status`,
             `create_time`, `update_time`, `total_distance`, `estimated_duration`)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """,
        "Route_Detail": """
            INSERT INTO `Route_Detail`
            (`route_id`, `detail_description`, `cultural_background`, `tips`)
            VALUES (%s, %s, %s, %s)
        """,
        "Route_POI": """
            INSERT INTO `Route_POI`
            (`route_poi_id`, `route_id`, `poi_id`, `sequence_order`, `segment_distance`, `estimated_time`, `note`)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """,
        "Review": """
            INSERT INTO `Review`
            (`review_id`, `route_id`, `user_id`, `rating`, `comment`, `review_time`)
            VALUES (%s, %s, %s, %s, %s, %s)
        """,
        "User_Collection": """
            INSERT INTO `User_Collection`
            (`collection_id`, `user_id`, `route_id`, `collect_time`)
            VALUES (%s, %s, %s, %s)
        """,
        "Route_View_Log": """
            INSERT INTO `Route_View_Log`
            (`view_id`, `route_id`, `user_id`, `ip_address`, `view_time`)
            VALUES (%s, %s, %s, %s, %s)
        """,
    }
    with connect_db(config) as conn:
        with conn.cursor() as cursor:
            cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
        try:
            for table_name in CSV_TABLE_ORDER:
                insert_batches(conn, sql_map[table_name], dataset[table_name], batch_size)
            with conn.cursor() as cursor:
                cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
            conn.commit()
        except Exception:
            conn.rollback()
            raise


def import_with_load_data(config: DBConfig, output_dir: Path) -> None:
    sql_text = build_load_data_sql(output_dir)
    with connect_db(config, local_infile=True) as conn:
        with conn.cursor() as cursor:
            for statement in [part.strip() for part in sql_text.split(";") if part.strip()]:
                cursor.execute(statement)
        conn.commit()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate industrial-scale benchmark data for CityPulse.")
    parser.add_argument("--profile", choices=sorted(PROFILE_PRESETS), default="thesis_demo")
    parser.add_argument("--users", type=int)
    parser.add_argument("--pois", type=int)
    parser.add_argument("--routes", type=int)
    parser.add_argument("--reviews", type=int)
    parser.add_argument("--collections", type=int)
    parser.add_argument("--view-logs", type=int, dest="view_logs")
    parser.add_argument("--city-ids", help="Comma-separated city_id list. Default uses all cities.")
    parser.add_argument("--batch-size", type=int, default=2000)
    parser.add_argument("--import-method", choices=("none", "executemany", "load-data"), default="none")
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument(
        "--use-amap-ratio",
        type=float,
        default=0.0,
        help="Sample ratio for AMap walking-route calibration. Recommended 0.00 ~ 0.10.",
    )
    parser.add_argument("--seed", type=int, default=20260616)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    random.seed(args.seed)
    Faker.seed(args.seed)

    config = load_config()
    target = PROFILE_PRESETS[args.profile].copy()
    for field in ("users", "pois", "routes", "reviews", "collections", "view_logs"):
        value = getattr(args, field)
        if value is not None:
            target[field] = value

    cities, categories, themes, max_ids = fetch_dimensions(config)
    allowed_city_ids = choose_city_ids(cities, args.city_ids)
    city_map = {city.city_id: city for city in cities if city.city_id in allowed_city_ids}
    if not city_map:
        raise RuntimeError("No valid city_id selected.")

    output_dir = args.output_dir or build_output_dir(args.profile)
    user_rows = generate_users(target["users"], max_ids["User"])
    user_ids = [row[0] for row in user_rows]

    poi_rows, poi_detail_rows, poi_by_city = generate_pois(
        target["pois"],
        max_ids["POI"],
        city_map,
        categories,
        allowed_city_ids,
    )

    route_rows, route_detail_rows, route_poi_rows, published_route_ids = generate_routes(
        target["routes"],
        max_ids["Route"],
        max_ids["Route_POI"],
        city_map,
        themes,
        user_ids,
        poi_by_city,
        config,
        use_amap_ratio=max(0.0, min(1.0, args.use_amap_ratio)),
    )
    if not published_route_ids:
        published_route_ids = [row[0] for row in route_rows]

    review_rows = generate_reviews(target["reviews"], max_ids["Review"], user_ids, published_route_ids)
    collection_rows = generate_collections(
        target["collections"],
        max_ids["User_Collection"],
        user_ids,
        published_route_ids,
    )
    view_log_rows = generate_view_logs(
        target["view_logs"],
        max_ids["Route_View_Log"],
        user_ids,
        published_route_ids,
    )

    dataset = {
        "User": user_rows,
        "POI": poi_rows,
        "POI_Detail": poi_detail_rows,
        "Route": route_rows,
        "Route_Detail": route_detail_rows,
        "Route_POI": route_poi_rows,
        "Review": review_rows,
        "User_Collection": collection_rows,
        "Route_View_Log": view_log_rows,
    }

    headers = {
        "User": ["user_id", "username", "password", "phone_number", "avatar_url", "role", "register_time", "last_login"],
        "POI": ["poi_id", "poi_name", "category_id", "city_id", "address", "latitude", "longitude", "description", "image_url"],
        "POI_Detail": ["poi_id", "cultural_story", "visit_tips", "opening_hours"],
        "Route": [
            "route_id",
            "route_name",
            "theme_id",
            "city_id",
            "description",
            "cover_image_url",
            "creator_id",
            "status",
            "create_time",
            "update_time",
            "total_distance",
            "estimated_duration",
        ],
        "Route_Detail": ["route_id", "detail_description", "cultural_background", "tips"],
        "Route_POI": ["route_poi_id", "route_id", "poi_id", "sequence_order", "segment_distance", "estimated_time", "note"],
        "Review": ["review_id", "route_id", "user_id", "rating", "comment", "review_time"],
        "User_Collection": ["collection_id", "user_id", "route_id", "collect_time"],
        "Route_View_Log": ["view_id", "route_id", "user_id", "ip_address", "view_time"],
    }

    print(f"[info] output_dir={output_dir}")
    summary = {}
    for table_name in CSV_TABLE_ORDER:
        csv_path = output_dir / f"{table_name}.csv"
        summary[table_name] = write_csv(csv_path, headers[table_name], dataset[table_name])
        print(f"[csv] {table_name:<15} rows={summary[table_name]}")

    load_sql_path = output_dir / "load_all.sql"
    load_sql_path.write_text(build_load_data_sql(output_dir), encoding="utf-8")
    print(f"[sql] generated {load_sql_path}")

    started_at = time.perf_counter()
    if args.import_method == "executemany":
        import_with_executemany(config, dataset, args.batch_size)
        print(f"[import] executemany completed in {time.perf_counter() - started_at:.2f}s")
    elif args.import_method == "load-data":
        import_with_load_data(config, output_dir)
        print(f"[import] load-data completed in {time.perf_counter() - started_at:.2f}s")
    else:
        print("[import] skipped")

    print("[done] benchmark dataset is ready.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
