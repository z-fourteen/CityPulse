from citywalk_backend.db.connection import get_cursor


class StatsRepository:
    """Database access methods for statistic views and cached route metrics."""

    CACHE_TABLE = "Route_Stats_Cache"

    def refresh_route_stats_cache(self):
        truncate_sql = f"TRUNCATE TABLE `{self.CACHE_TABLE}`"
        insert_sql = f"""
            INSERT INTO `{self.CACHE_TABLE}` (
                `route_id`,
                `route_name`,
                `view_count`,
                `collect_count`,
                `review_count`,
                `avg_rating`,
                `min_rating`,
                `max_rating`,
                `popularity_score`,
                `refreshed_at`
            )
            SELECT
                r.`route_id`,
                r.`route_name`,
                COALESCE(v.`view_count`, 0) AS `view_count`,
                COALESCE(c.`collect_count`, 0) AS `collect_count`,
                COALESCE(rv.`review_count`, 0) AS `review_count`,
                COALESCE(rv.`avg_rating`, 0) AS `avg_rating`,
                COALESCE(rv.`min_rating`, 0) AS `min_rating`,
                COALESCE(rv.`max_rating`, 0) AS `max_rating`,
                ROUND(
                    COALESCE(v.`view_count`, 0) * 0.3
                    + COALESCE(c.`collect_count`, 0) * 0.5
                    + COALESCE(rv.`avg_rating`, 0) * 100 * 0.2,
                    2
                ) AS `popularity_score`,
                CURRENT_TIMESTAMP AS `refreshed_at`
            FROM `Route` r
            LEFT JOIN (
                SELECT `route_id`, COUNT(*) AS `view_count`
                FROM `Route_View_Log`
                GROUP BY `route_id`
            ) v ON r.`route_id` = v.`route_id`
            LEFT JOIN (
                SELECT `route_id`, COUNT(*) AS `collect_count`
                FROM `User_Collection`
                GROUP BY `route_id`
            ) c ON r.`route_id` = c.`route_id`
            LEFT JOIN (
                SELECT
                    `route_id`,
                    COUNT(*) AS `review_count`,
                    COALESCE(ROUND(AVG(`rating`), 2), 0) AS `avg_rating`,
                    COALESCE(MIN(`rating`), 0) AS `min_rating`,
                    COALESCE(MAX(`rating`), 0) AS `max_rating`
                FROM `Review`
                GROUP BY `route_id`
            ) rv ON r.`route_id` = rv.`route_id`
        """
        with get_cursor(commit=True) as cursor:
            cursor.execute(truncate_sql)
            cursor.execute(insert_sql)

    def refresh_route_stats_cache_for_route(self, route_id, cursor=None):
        upsert_route_sql = f"""
            INSERT INTO `{self.CACHE_TABLE}` (
                `route_id`,
                `route_name`,
                `refreshed_at`
            )
            SELECT
                r.`route_id`,
                r.`route_name`,
                CURRENT_TIMESTAMP AS `refreshed_at`
            FROM `Route` r
            WHERE r.`route_id` = %s
            ON DUPLICATE KEY UPDATE
                `route_name` = VALUES(`route_name`),
                `refreshed_at` = VALUES(`refreshed_at`)
        """
        update_stats_sql = f"""
            UPDATE `{self.CACHE_TABLE}` rs
            JOIN (
                SELECT COUNT(*) AS `view_count`
                FROM `Route_View_Log`
                WHERE `route_id` = %s
            ) v
            JOIN (
                SELECT COUNT(*) AS `collect_count`
                FROM `User_Collection`
                WHERE `route_id` = %s
            ) c
            JOIN (
                SELECT
                    COUNT(*) AS `review_count`,
                    COALESCE(ROUND(AVG(`rating`), 2), 0) AS `avg_rating`,
                    COALESCE(MIN(`rating`), 0) AS `min_rating`,
                    COALESCE(MAX(`rating`), 0) AS `max_rating`
                FROM `Review`
                WHERE `route_id` = %s
            ) rv
            SET
                rs.`view_count` = v.`view_count`,
                rs.`collect_count` = c.`collect_count`,
                rs.`review_count` = rv.`review_count`,
                rs.`avg_rating` = rv.`avg_rating`,
                rs.`min_rating` = rv.`min_rating`,
                rs.`max_rating` = rv.`max_rating`,
                rs.`popularity_score` = ROUND(
                    v.`view_count` * 0.3
                    + c.`collect_count` * 0.5
                    + rv.`avg_rating` * 100 * 0.2,
                    2
                ),
                rs.`refreshed_at` = CURRENT_TIMESTAMP
            WHERE rs.`route_id` = %s
        """
        if cursor is not None:
            cursor.execute(upsert_route_sql, (route_id,))
            cursor.execute(update_stats_sql, (route_id, route_id, route_id, route_id))
            return cursor.rowcount
        with get_cursor(commit=True) as managed_cursor:
            managed_cursor.execute(upsert_route_sql, (route_id,))
            managed_cursor.execute(update_stats_sql, (route_id, route_id, route_id, route_id))
            return managed_cursor.rowcount

    def increment_route_view_count(self, route_id, delta=1):
        sql = f"""
            UPDATE `{self.CACHE_TABLE}`
            SET
                `view_count` = GREATEST(0, `view_count` + %s),
                `popularity_score` = ROUND(
                    GREATEST(0, `view_count` + %s) * 0.3
                    + `collect_count` * 0.5
                    + `avg_rating` * 100 * 0.2,
                    2
                ),
                `refreshed_at` = CURRENT_TIMESTAMP
            WHERE `route_id` = %s
        """
        with get_cursor(commit=True) as cursor:
            cursor.execute(sql, (int(delta), int(delta), route_id))
            affected = cursor.rowcount
        if affected == 0:
            return self.refresh_route_stats_cache_for_route(route_id)
        return affected

    def increment_route_collect_count(self, route_id, delta=1):
        sql = f"""
            UPDATE `{self.CACHE_TABLE}`
            SET
                `collect_count` = GREATEST(0, `collect_count` + %s),
                `popularity_score` = ROUND(
                    `view_count` * 0.3
                    + GREATEST(0, `collect_count` + %s) * 0.5
                    + `avg_rating` * 100 * 0.2,
                    2
                ),
                `refreshed_at` = CURRENT_TIMESTAMP
            WHERE `route_id` = %s
        """
        with get_cursor(commit=True) as cursor:
            cursor.execute(sql, (int(delta), int(delta), route_id))
            affected = cursor.rowcount
        if affected == 0:
            return self.refresh_route_stats_cache_for_route(route_id)
        return affected

    def refresh_route_review_stats(self, route_id):
        sql = f"""
            UPDATE `{self.CACHE_TABLE}` rs
            JOIN (
                SELECT
                    COUNT(*) AS `review_count`,
                    COALESCE(ROUND(AVG(`rating`), 2), 0) AS `avg_rating`,
                    COALESCE(MIN(`rating`), 0) AS `min_rating`,
                    COALESCE(MAX(`rating`), 0) AS `max_rating`
                FROM `Review`
                WHERE `route_id` = %s
            ) rv
            SET
                rs.`review_count` = rv.`review_count`,
                rs.`avg_rating` = rv.`avg_rating`,
                rs.`min_rating` = rv.`min_rating`,
                rs.`max_rating` = rv.`max_rating`,
                rs.`popularity_score` = ROUND(
                    rs.`view_count` * 0.3
                    + rs.`collect_count` * 0.5
                    + rv.`avg_rating` * 100 * 0.2,
                    2
                ),
                rs.`refreshed_at` = CURRENT_TIMESTAMP
            WHERE rs.`route_id` = %s
        """
        with get_cursor(commit=True) as cursor:
            cursor.execute(sql, (route_id, route_id))
            affected = cursor.rowcount
        if affected == 0:
            return self.refresh_route_stats_cache_for_route(route_id)
        return affected

    def route_stats_table_name(self):
        return self.CACHE_TABLE

    def top_routes(self, limit=10):
        table_name = self.route_stats_table_name()
        sql = f"""
            SELECT `route_id`, `route_name`, `view_count`, `collect_count`, `avg_rating`, `popularity_score`
            FROM `{table_name}`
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
