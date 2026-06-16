from citywalk_backend.db.connection import get_cursor


class StatsRepository:
    """Database access methods for statistic views and cached route metrics."""

    CACHE_TABLE = "Route_Stats_Cache"

    def ensure_route_stats_cache_table(self):
        sql = f"""
            CREATE TABLE IF NOT EXISTS `{self.CACHE_TABLE}` (
                `route_id` INT NOT NULL,
                `route_name` VARCHAR(100) NOT NULL,
                `view_count` INT NOT NULL DEFAULT 0,
                `collect_count` INT NOT NULL DEFAULT 0,
                `review_count` INT NOT NULL DEFAULT 0,
                `avg_rating` DECIMAL(4,2) NOT NULL DEFAULT 0.00,
                `min_rating` DECIMAL(4,2) NOT NULL DEFAULT 0.00,
                `max_rating` DECIMAL(4,2) NOT NULL DEFAULT 0.00,
                `popularity_score` DECIMAL(12,2) NOT NULL DEFAULT 0.00,
                `refreshed_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (`route_id`),
                KEY `idx_route_stats_cache_popularity` (`popularity_score` DESC, `route_id` DESC),
                KEY `idx_route_stats_cache_rating` (`avg_rating` DESC, `route_id` DESC)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """
        with get_cursor(commit=True) as cursor:
            cursor.execute(sql)

    def refresh_route_stats_cache(self):
        self.ensure_route_stats_cache_table()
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

    def refresh_route_stats_cache_for_route(self, route_id):
        self.ensure_route_stats_cache_table()
        delete_sql = f"DELETE FROM `{self.CACHE_TABLE}` WHERE `route_id` = %s"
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
                WHERE `route_id` = %s
                GROUP BY `route_id`
            ) v ON r.`route_id` = v.`route_id`
            LEFT JOIN (
                SELECT `route_id`, COUNT(*) AS `collect_count`
                FROM `User_Collection`
                WHERE `route_id` = %s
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
                WHERE `route_id` = %s
                GROUP BY `route_id`
            ) rv ON r.`route_id` = rv.`route_id`
            WHERE r.`route_id` = %s
        """
        with get_cursor(commit=True) as cursor:
            cursor.execute(delete_sql, (route_id,))
            cursor.execute(insert_sql, (route_id, route_id, route_id, route_id))

    def route_stats_table_name(self):
        self.ensure_route_stats_cache_table()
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
