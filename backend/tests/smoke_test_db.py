from pathlib import Path
import sys


BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import db_config
from app.db.connection import get_connection, ping_database


def fetch_one(cursor, sql, params=None):
    cursor.execute(sql, params or ())
    return cursor.fetchone()


def fetch_all(cursor, sql, params=None):
    cursor.execute(sql, params or ())
    return cursor.fetchall()


def main():
    print(f"Connecting to MySQL database: {db_config.host}:{db_config.port}/{db_config.database}")

    if not ping_database():
        raise RuntimeError("Database ping failed.")

    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            current_db = fetch_one(cursor, "SELECT DATABASE() AS database_name")
            route_count = fetch_one(cursor, "SELECT COUNT(*) AS count FROM `Route`")
            poi_count = fetch_one(cursor, "SELECT COUNT(*) AS count FROM `POI`")
            stats_rows = fetch_all(
                cursor,
                """
                SELECT route_id, route_name, view_count, collect_count, avg_rating, popularity_score
                FROM Route_Stats
                ORDER BY popularity_score DESC
                LIMIT 3
                """,
            )

            cursor.execute(
                """
                INSERT INTO Route_View_Log (route_id, user_id, ip_address)
                VALUES (%s, %s, %s)
                """,
                (1, None, "127.0.0.1"),
            )
            connection.rollback()

        print(f"Connected database: {current_db['database_name']}")
        print(f"Route rows: {route_count['count']}")
        print(f"POI rows: {poi_count['count']}")
        print("Top route stats:")
        for row in stats_rows:
            print(
                f"  #{row['route_id']} {row['route_name']} "
                f"views={row['view_count']} collections={row['collect_count']} "
                f"rating={row['avg_rating']} popularity={row['popularity_score']}"
            )
        print("Transaction rollback check: ok")
    finally:
        connection.close()


if __name__ == "__main__":
    main()
