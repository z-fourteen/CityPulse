from citywalk_backend.db.connection import get_cursor


class StatsRepository:
    """Database access methods for statistic views."""

    def top_routes(self, limit=10):
        sql = """
            SELECT `route_id`, `route_name`, `view_count`, `collect_count`, `avg_rating`, `popularity_score`
            FROM `Route_Stats`
            ORDER BY `popularity_score` DESC
            LIMIT %s
        """
        with get_cursor() as cursor:
            cursor.execute(sql, (limit,))
            return cursor.fetchall()

    def top_pois(self, limit=10):
        sql = """
            SELECT `poi_id`, `poi_name`, `route_count`, `published_route_count`, `visit_count`
            FROM `POI_Stats`
            ORDER BY `published_route_count` DESC, `route_count` DESC
            LIMIT %s
        """
        with get_cursor() as cursor:
            cursor.execute(sql, (limit,))
            return cursor.fetchall()

