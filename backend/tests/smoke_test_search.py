from citywalk_backend.db.connection import get_cursor
from citywalk_backend.services.route_service import RouteService


def _first_value(sql):
    with get_cursor() as cursor:
        cursor.execute(sql)
        row = cursor.fetchone()
    if not row:
        return None
    return next(iter(row.values()))


def main():
    route_keyword = _first_value(
        """
        SELECT `route_name`
        FROM `Route`
        WHERE `status` = 'published'
          AND CHAR_LENGTH(`route_name`) >= 2
        ORDER BY `route_id`
        LIMIT 1
        """
    )
    poi_keyword = _first_value(
        """
        SELECT p.`poi_name`
        FROM `Route_POI` rp
        JOIN `Route` r ON rp.`route_id` = r.`route_id`
        JOIN `POI` p ON rp.`poi_id` = p.`poi_id`
        WHERE r.`status` = 'published'
          AND CHAR_LENGTH(p.`poi_name`) >= 2
        ORDER BY r.`route_id`, rp.`sequence_order`
        LIMIT 1
        """
    )
    if not route_keyword or not poi_keyword:
        raise AssertionError("Search smoke test needs at least one published route and POI.")

    service = RouteService()
    route_results = service.search_routes(route_keyword, limit=5)
    poi_results = service.search_routes(poi_keyword, limit=5)

    if not route_results:
        raise AssertionError(f"Route keyword search returned no rows: {route_keyword}")
    if not poi_results:
        raise AssertionError(f"POI keyword search returned no rows: {poi_keyword}")

    print("Search smoke test passed.")
    print(f"Route keyword: {route_keyword}")
    print(f"Route search rows: {len(route_results)}")
    print(f"POI keyword: {poi_keyword}")
    print(f"POI search rows: {len(poi_results)}")


if __name__ == "__main__":
    main()
