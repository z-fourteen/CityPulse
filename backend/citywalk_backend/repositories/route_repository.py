from citywalk_backend.db.connection import get_cursor
from citywalk_backend.repositories.stats_repository import StatsRepository


class RouteRepository:
    """Database access methods for route-related queries."""

    def __init__(self, stats_repository=None):
        self.stats_repository = stats_repository or StatsRepository()

    def _execute_write(self, sql, params, cursor=None):
        if cursor is not None:
            cursor.execute(sql, params)
            return cursor.lastrowid or cursor.rowcount
        with get_cursor(commit=True) as managed_cursor:
            managed_cursor.execute(sql, params)
            return managed_cursor.lastrowid or managed_cursor.rowcount

    def list_published(self, city_id=None, theme_id=None, sort_by="hot", limit=None, offset=0):
        stats_table = self.stats_repository.route_stats_table_name()
        order_sql = {
            "hot": "rs.`popularity_score` DESC, r.`route_id` DESC",
            "latest": "r.`create_time` DESC",
            "updated": "r.`update_time` DESC, r.`create_time` DESC, r.`route_id` DESC",
            "rating": "rs.`avg_rating` DESC, rs.`popularity_score` DESC",
        }.get(sort_by, "rs.`popularity_score` DESC, r.`route_id` DESC")

        conditions = ["r.`status` = 'published'"]
        params = []
        if city_id is not None:
            conditions.append("r.`city_id` = %s")
            params.append(city_id)
        if theme_id is not None:
            conditions.append("r.`theme_id` = %s")
            params.append(theme_id)

        sql = f"""
            SELECT
                r.`route_id`,
                r.`route_name`,
                t.`theme_name`,
                c.`city_name`,
                r.`description`,
                r.`cover_image_url`,
                r.`total_distance`,
                r.`estimated_duration`,
                rs.`view_count`,
                rs.`collect_count`,
                rs.`review_count`,
                rs.`avg_rating`,
                rs.`popularity_score`
            FROM `Route` r
            JOIN `Theme` t ON r.`theme_id` = t.`theme_id`
            JOIN `City` c ON r.`city_id` = c.`city_id`
            JOIN `{stats_table}` rs ON r.`route_id` = rs.`route_id`
            WHERE {" AND ".join(conditions)}
            ORDER BY {order_sql}
        """
        if limit is not None:
            sql += "\n LIMIT %s OFFSET %s"
            params.extend((int(limit), max(0, int(offset))))
        with get_cursor() as cursor:
            cursor.execute(sql, tuple(params))
            return cursor.fetchall()

    def list_published_light(self, city_id=None, theme_id=None, sort_by="updated", limit=None, offset=0):
        order_sql = {
            "latest": "r.`create_time` DESC, r.`route_id` DESC",
            "updated": "r.`update_time` DESC, r.`create_time` DESC, r.`route_id` DESC",
        }.get(sort_by, "r.`update_time` DESC, r.`create_time` DESC, r.`route_id` DESC")

        conditions = ["r.`status` = 'published'"]
        params = []
        if city_id is not None:
            conditions.append("r.`city_id` = %s")
            params.append(city_id)
        if theme_id is not None:
            conditions.append("r.`theme_id` = %s")
            params.append(theme_id)

        sql = f"""
            SELECT
                r.`route_id`,
                r.`route_name`,
                t.`theme_name`,
                c.`city_name`,
                r.`description`,
                r.`cover_image_url`,
                r.`total_distance`,
                r.`estimated_duration`,
                0 AS `view_count`,
                0 AS `collect_count`,
                0 AS `review_count`,
                0 AS `avg_rating`,
                0 AS `popularity_score`
            FROM `Route` r
            JOIN `Theme` t ON r.`theme_id` = t.`theme_id`
            JOIN `City` c ON r.`city_id` = c.`city_id`
            WHERE {" AND ".join(conditions)}
            ORDER BY {order_sql}
        """
        if limit is not None:
            sql += "\n LIMIT %s OFFSET %s"
            params.extend((int(limit), max(0, int(offset))))
        with get_cursor() as cursor:
            cursor.execute(sql, tuple(params))
            return cursor.fetchall()

    def search_published(self, keyword, city_id=None, theme_id=None, limit=20, offset=0):
        keyword = (keyword or "").strip()
        if not keyword:
            return self.list_published_light(
                city_id=city_id,
                theme_id=theme_id,
                sort_by="updated",
                limit=limit,
                offset=offset,
            )

        row_limit = max(1, int(limit or 20)) + max(0, int(offset or 0))
        route_matches = list(self._search_route_fields(keyword, city_id, theme_id, row_limit))
        poi_matches = list(self._search_route_pois(keyword, city_id, theme_id, row_limit))

        merged = []
        seen_route_ids = set()
        for route in route_matches + poi_matches:
            route_id = route.get("route_id")
            if route_id in seen_route_ids:
                continue
            seen_route_ids.add(route_id)
            merged.append(route)

        start = max(0, int(offset or 0))
        end = start + max(1, int(limit or 20))
        return merged[start:end]

    def _search_route_fields(self, keyword, city_id, theme_id, limit):
        stats_table = self.stats_repository.route_stats_table_name()
        like_keyword = f"%{keyword}%"
        conditions = [
            "r.`status` = 'published'",
            """(
                r.`route_name` LIKE %s
                OR r.`description` LIKE %s
                OR c.`city_name` LIKE %s
                OR t.`theme_name` LIKE %s
                OR r.`requested_theme_name` LIKE %s
            )""",
        ]
        params = [like_keyword, like_keyword, like_keyword, like_keyword, like_keyword]
        if city_id is not None:
            conditions.append("r.`city_id` = %s")
            params.append(city_id)
        if theme_id is not None:
            conditions.append("r.`theme_id` = %s")
            params.append(theme_id)

        sql = f"""
            SELECT
                r.`route_id`,
                r.`route_name`,
                COALESCE(t.`theme_name`, r.`requested_theme_name`, '') AS `theme_name`,
                c.`city_name`,
                r.`description`,
                r.`cover_image_url`,
                r.`total_distance`,
                r.`estimated_duration`,
                COALESCE(rs.`view_count`, 0) AS `view_count`,
                COALESCE(rs.`collect_count`, 0) AS `collect_count`,
                COALESCE(rs.`review_count`, 0) AS `review_count`,
                COALESCE(rs.`avg_rating`, 0) AS `avg_rating`,
                COALESCE(rs.`popularity_score`, 0) AS `popularity_score`
            FROM `Route` r
            LEFT JOIN `Theme` t ON r.`theme_id` = t.`theme_id`
            JOIN `City` c ON r.`city_id` = c.`city_id`
            LEFT JOIN `{stats_table}` rs ON r.`route_id` = rs.`route_id`
            WHERE {" AND ".join(conditions)}
            ORDER BY
                CASE
                    WHEN r.`route_name` LIKE %s THEN 0
                    WHEN c.`city_name` LIKE %s THEN 1
                    WHEN COALESCE(t.`theme_name`, r.`requested_theme_name`, '') LIKE %s THEN 2
                    ELSE 3
                END,
                r.`update_time` DESC,
                r.`route_id` DESC
            LIMIT %s
        """
        params.extend((like_keyword, like_keyword, like_keyword, int(limit)))
        with get_cursor() as cursor:
            cursor.execute(sql, tuple(params))
            return cursor.fetchall()

    def _search_route_pois(self, keyword, city_id, theme_id, limit):
        stats_table = self.stats_repository.route_stats_table_name()
        like_keyword = f"%{keyword}%"
        conditions = [
            "r.`status` = 'published'",
            "p.`poi_name` LIKE %s",
        ]
        params = [like_keyword]
        if city_id is not None:
            conditions.append("r.`city_id` = %s")
            params.append(city_id)
        if theme_id is not None:
            conditions.append("r.`theme_id` = %s")
            params.append(theme_id)

        sql = f"""
            SELECT
                r.`route_id`,
                r.`route_name`,
                COALESCE(t.`theme_name`, r.`requested_theme_name`, '') AS `theme_name`,
                c.`city_name`,
                r.`description`,
                r.`cover_image_url`,
                r.`total_distance`,
                r.`estimated_duration`,
                COALESCE(rs.`view_count`, 0) AS `view_count`,
                COALESCE(rs.`collect_count`, 0) AS `collect_count`,
                COALESCE(rs.`review_count`, 0) AS `review_count`,
                COALESCE(rs.`avg_rating`, 0) AS `avg_rating`,
                COALESCE(rs.`popularity_score`, 0) AS `popularity_score`
            FROM `Route_POI` rp
            JOIN `POI` p ON rp.`poi_id` = p.`poi_id`
            JOIN `Route` r ON rp.`route_id` = r.`route_id`
            LEFT JOIN `Theme` t ON r.`theme_id` = t.`theme_id`
            JOIN `City` c ON r.`city_id` = c.`city_id`
            LEFT JOIN `{stats_table}` rs ON r.`route_id` = rs.`route_id`
            WHERE {" AND ".join(conditions)}
            ORDER BY
                rs.`popularity_score` DESC,
                r.`update_time` DESC,
                r.`route_id` DESC
            LIMIT %s
        """
        params.append(int(limit))
        with get_cursor() as cursor:
            cursor.execute(sql, tuple(params))
            return cursor.fetchall()

    def get_detail(self, route_id):
        stats_table = self.stats_repository.route_stats_table_name()
        sql = """
            SELECT
                r.`route_id`,
                r.`route_name`,
                r.`creator_id`,
                COALESCE(t.`theme_name`, r.`requested_theme_name`, '未分类') AS `theme_name`,
                c.`city_name`,
                u.`username` AS `creator_name`,
                r.`description`,
                r.`cover_image_url`,
                r.`total_distance`,
                r.`estimated_duration`,
                r.`requested_theme_name`,
                rd.`detail_description`,
                rd.`cultural_background`,
                rd.`tips`,
                rs.`view_count`,
                rs.`collect_count`,
                rs.`review_count`,
                rs.`avg_rating`,
                rs.`popularity_score`
            FROM `Route` r
            LEFT JOIN `Theme` t ON r.`theme_id` = t.`theme_id`
            JOIN `City` c ON r.`city_id` = c.`city_id`
            JOIN `User` u ON r.`creator_id` = u.`user_id`
            JOIN `{stats_table}` rs ON r.`route_id` = rs.`route_id`
            LEFT JOIN `Route_Detail` rd ON r.`route_id` = rd.`route_id`
            WHERE r.`route_id` = %s
              AND r.`status` = 'published'
        """.format(stats_table=stats_table)
        with get_cursor() as cursor:
            cursor.execute(sql, (route_id,))
            return cursor.fetchone()

    def get_detail_base(self, route_id):
        stats_table = self.stats_repository.route_stats_table_name()
        sql = """
            SELECT
                r.`route_id`,
                r.`route_name`,
                r.`creator_id`,
                COALESCE(t.`theme_name`, r.`requested_theme_name`, '未分类') AS `theme_name`,
                c.`city_name`,
                u.`username` AS `creator_name`,
                r.`description`,
                r.`cover_image_url`,
                r.`total_distance`,
                r.`estimated_duration`,
                r.`requested_theme_name`,
                rd.`detail_description`,
                rd.`cultural_background`,
                rd.`tips`,
                rs.`view_count`,
                rs.`collect_count`,
                rs.`review_count`,
                rs.`avg_rating`,
                rs.`popularity_score`
            FROM `Route` r
            LEFT JOIN `Theme` t ON r.`theme_id` = t.`theme_id`
            JOIN `City` c ON r.`city_id` = c.`city_id`
            JOIN `User` u ON r.`creator_id` = u.`user_id`
            JOIN `{stats_table}` rs ON r.`route_id` = rs.`route_id`
            LEFT JOIN `Route_Detail` rd ON r.`route_id` = rd.`route_id`
            WHERE r.`route_id` = %s
              AND r.`status` = 'published'
        """.format(stats_table=stats_table)
        with get_cursor() as cursor:
            cursor.execute(sql, (route_id,))
            return cursor.fetchone()

    def get_detail_for_admin(self, route_id):
        stats_table = self.stats_repository.route_stats_table_name()
        sql = """
            SELECT
                r.`route_id`,
                r.`route_name`,
                r.`creator_id`,
                COALESCE(t.`theme_name`, r.`requested_theme_name`, '未分类') AS `theme_name`,
                c.`city_name`,
                u.`username` AS `creator_name`,
                r.`description`,
                r.`cover_image_url`,
                r.`total_distance`,
                r.`estimated_duration`,
                r.`requested_theme_name`,
                r.`status`,
                r.`create_time`,
                rd.`detail_description`,
                rd.`cultural_background`,
                rd.`tips`,
                COALESCE(rs.`view_count`, 0) AS `view_count`,
                COALESCE(rs.`collect_count`, 0) AS `collect_count`,
                COALESCE(rs.`review_count`, 0) AS `review_count`,
                rs.`avg_rating`,
                COALESCE(rs.`popularity_score`, 0) AS `popularity_score`
            FROM `Route` r
            LEFT JOIN `Theme` t ON r.`theme_id` = t.`theme_id`
            JOIN `City` c ON r.`city_id` = c.`city_id`
            JOIN `User` u ON r.`creator_id` = u.`user_id`
            LEFT JOIN `{stats_table}` rs ON r.`route_id` = rs.`route_id`
            LEFT JOIN `Route_Detail` rd ON r.`route_id` = rd.`route_id`
            WHERE r.`route_id` = %s
        """.format(stats_table=stats_table)
        with get_cursor() as cursor:
            cursor.execute(sql, (route_id,))
            return cursor.fetchone()

    def get_route_for_permission(self, route_id, cursor=None):
        sql = """
            SELECT
                `route_id`,
                `creator_id`,
                `status`,
                `theme_id`,
                `requested_theme_name`
            FROM `Route`
            WHERE `route_id` = %s
        """
        if cursor is not None:
            cursor.execute(sql, (route_id,))
            return cursor.fetchone()
        with get_cursor() as cursor:
            cursor.execute(sql, (route_id,))
            return cursor.fetchone()

    def list_route_pois(self, route_id):
        sql = """
            SELECT
                rp.`sequence_order`,
                p.`poi_id`,
                p.`poi_name`,
                cat.`category_name`,
                p.`address`,
                p.`latitude`,
                p.`longitude`,
                p.`description`,
                p.`image_url`,
                rp.`segment_distance`,
                rp.`estimated_time`,
                rp.`note`
            FROM `Route_POI` rp
            JOIN `POI` p ON rp.`poi_id` = p.`poi_id`
            JOIN `Category` cat ON p.`category_id` = cat.`category_id`
            WHERE rp.`route_id` = %s
            ORDER BY rp.`sequence_order` ASC
        """
        with get_cursor() as cursor:
            cursor.execute(sql, (route_id,))
            return cursor.fetchall()

    def list_poi_summaries_for_routes(self, route_ids, limit_per_route=4):
        if not route_ids:
            return {}

        placeholders = ", ".join(["%s"] * len(route_ids))
        sql = f"""
            SELECT
                `route_id`,
                `poi_name`,
                `sequence_order`
            FROM (
                SELECT
                    rp.`route_id`,
                    p.`poi_name`,
                    rp.`sequence_order`,
                    ROW_NUMBER() OVER (
                        PARTITION BY rp.`route_id`
                        ORDER BY rp.`sequence_order` ASC
                    ) AS `row_num`
                FROM `Route_POI` rp
                JOIN `POI` p ON rp.`poi_id` = p.`poi_id`
                WHERE rp.`route_id` IN ({placeholders})
            ) ranked
            WHERE `row_num` <= %s
            ORDER BY `route_id` ASC, `sequence_order` ASC
        """
        params = tuple(route_ids) + (int(limit_per_route),)
        with get_cursor() as cursor:
            cursor.execute(sql, params)
            rows = cursor.fetchall()

        summaries = {route_id: [] for route_id in route_ids}
        for row in rows:
            summaries.setdefault(row["route_id"], []).append(row["poi_name"])
        return summaries

    def list_route_pois_for_routes(self, route_ids):
        if not route_ids:
            return {}
        placeholders = ", ".join(["%s"] * len(route_ids))
        sql = f"""
            SELECT
                rp.`route_id`,
                rp.`sequence_order`,
                p.`poi_id`,
                p.`poi_name`,
                cat.`category_name`,
                p.`address`,
                p.`latitude`,
                p.`longitude`,
                p.`description`,
                p.`image_url`,
                rp.`segment_distance`,
                rp.`estimated_time`,
                rp.`note`
            FROM `Route_POI` rp
            JOIN `POI` p ON rp.`poi_id` = p.`poi_id`
            JOIN `Category` cat ON p.`category_id` = cat.`category_id`
            WHERE rp.`route_id` IN ({placeholders})
            ORDER BY rp.`route_id` ASC, rp.`sequence_order` ASC
        """
        with get_cursor() as cursor:
            cursor.execute(sql, tuple(route_ids))
            rows = cursor.fetchall()

        grouped = {route_id: [] for route_id in route_ids}
        for row in rows:
            grouped.setdefault(row["route_id"], []).append(row)
        return grouped

    def list_routes_by_poi(self, poi_id, limit=12):
        stats_table = self.stats_repository.route_stats_table_name()
        sql = """
            SELECT
                r.`route_id`,
                r.`route_name`,
                t.`theme_name`,
                c.`city_name`,
                r.`total_distance`,
                r.`estimated_duration`,
                rs.`avg_rating`,
                rs.`popularity_score`
            FROM `Route_POI` rp
            JOIN `Route` r ON rp.`route_id` = r.`route_id`
            JOIN `Theme` t ON r.`theme_id` = t.`theme_id`
            JOIN `City` c ON r.`city_id` = c.`city_id`
            JOIN `{stats_table}` rs ON r.`route_id` = rs.`route_id`
            WHERE rp.`poi_id` = %s
              AND r.`status` = 'published'
            GROUP BY
                r.`route_id`,
                r.`route_name`,
                t.`theme_name`,
                c.`city_name`,
                r.`total_distance`,
                r.`estimated_duration`,
                rs.`avg_rating`,
                rs.`popularity_score`
            ORDER BY rs.`popularity_score` DESC, r.`route_id` DESC
            LIMIT %s
        """.format(stats_table=stats_table)
        with get_cursor() as cursor:
            cursor.execute(sql, (poi_id, int(limit)))
            return cursor.fetchall()

    def list_by_creator(self, creator_id, published_only=False):
        stats_table = self.stats_repository.route_stats_table_name()
        status_filter = "AND r.`status` = 'published'" if published_only else ""
        sql = f"""
            SELECT
                r.`route_id`,
                r.`route_name`,
                COALESCE(t.`theme_name`, r.`requested_theme_name`, '未分类') AS `theme_name`,
                r.`requested_theme_name`,
                c.`city_name`,
                r.`description`,
                r.`cover_image_url`,
                r.`status`,
                r.`create_time`,
                r.`update_time`,
                r.`total_distance`,
                r.`estimated_duration`,
                rs.`view_count`,
                rs.`collect_count`,
                rs.`review_count`,
                rs.`avg_rating`,
                rs.`popularity_score`
            FROM `Route` r
            LEFT JOIN `Theme` t ON r.`theme_id` = t.`theme_id`
            JOIN `City` c ON r.`city_id` = c.`city_id`
            JOIN `{stats_table}` rs ON r.`route_id` = rs.`route_id`
            WHERE r.`creator_id` = %s
              {status_filter}
            ORDER BY r.`create_time` DESC, r.`route_id` DESC
        """
        with get_cursor() as cursor:
            cursor.execute(sql, (creator_id,))
            return cursor.fetchall()

    def add_view_log(self, route_id, user_id=None, ip_address=None):
        sql = """
            INSERT INTO `Route_View_Log` (`route_id`, `user_id`, `ip_address`)
            VALUES (%s, %s, %s)
        """
        with get_cursor(commit=True) as cursor:
            cursor.execute(sql, (route_id, user_id, ip_address))
            return cursor.rowcount

    def create_route(
        self,
        route_name,
        theme_id,
        city_id,
        requested_theme_name,
        description,
        cover_image_url,
        creator_id,
        status="draft",
        total_distance=0,
        estimated_duration=0,
        cursor=None,
    ):
        sql = """
            INSERT INTO `Route` (
                `route_name`, `theme_id`, `city_id`, `requested_theme_name`, `description`, `cover_image_url`,
                `creator_id`, `status`, `total_distance`, `estimated_duration`
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        return self._execute_write(
            sql,
            (
                route_name,
                theme_id,
                city_id,
                requested_theme_name,
                description,
                cover_image_url,
                creator_id,
                status,
                total_distance,
                estimated_duration,
            ),
            cursor=cursor,
        )

    def upsert_route_detail(self, route_id, detail_description=None, cultural_background=None, tips=None, cursor=None):
        sql = """
            INSERT INTO `Route_Detail` (`route_id`, `detail_description`, `cultural_background`, `tips`)
            VALUES (%s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                `detail_description` = VALUES(`detail_description`),
                `cultural_background` = VALUES(`cultural_background`),
                `tips` = VALUES(`tips`),
                `updated_at` = CURRENT_TIMESTAMP
        """
        return self._execute_write(
            sql,
            (route_id, detail_description, cultural_background, tips),
            cursor=cursor,
        )

    def add_route_poi(
        self,
        route_id,
        poi_id,
        sequence_order,
        segment_distance=0,
        estimated_time=0,
        note=None,
        cursor=None,
    ):
        sql = """
            INSERT INTO `Route_POI` (
                `route_id`, `poi_id`, `sequence_order`,
                `segment_distance`, `estimated_time`, `note`
            )
            VALUES (%s, %s, %s, %s, %s, %s)
        """
        return self._execute_write(
            sql,
            (route_id, poi_id, sequence_order, segment_distance, estimated_time, note),
            cursor=cursor,
        )

    def delete_route_pois(self, route_id, cursor=None):
        sql = "DELETE FROM `Route_POI` WHERE `route_id` = %s"
        return self._execute_write(sql, (route_id,), cursor=cursor)

    def update_route(
        self,
        route_id,
        route_name,
        theme_id,
        city_id,
        requested_theme_name,
        description,
        cover_image_url,
        total_distance,
        estimated_duration,
        cursor=None,
    ):
        sql = """
            UPDATE `Route`
            SET
                `route_name` = %s,
                `theme_id` = %s,
                `city_id` = %s,
                `requested_theme_name` = %s,
                `description` = %s,
                `cover_image_url` = %s,
                `total_distance` = %s,
                `estimated_duration` = %s
            WHERE `route_id` = %s
        """
        return self._execute_write(
            sql,
            (
                route_name,
                theme_id,
                city_id,
                requested_theme_name,
                description,
                cover_image_url,
                total_distance,
                estimated_duration,
                route_id,
            ),
            cursor=cursor,
        )

    def update_theme(self, route_id, theme_id, requested_theme_name=None, cursor=None):
        sql = """
            UPDATE `Route`
            SET
                `theme_id` = %s,
                `requested_theme_name` = %s
            WHERE `route_id` = %s
        """
        return self._execute_write(sql, (theme_id, requested_theme_name, route_id), cursor=cursor)

    def update_status(self, route_id, status, cursor=None):
        sql = """
            UPDATE `Route`
            SET `status` = %s
            WHERE `route_id` = %s
        """
        return self._execute_write(sql, (status, route_id), cursor=cursor)

    def update_pending_status(self, route_id, status, cursor=None):
        sql = """
            UPDATE `Route`
            SET `status` = %s
            WHERE `route_id` = %s
              AND `status` = 'pending'
        """
        return self._execute_write(sql, (status, route_id), cursor=cursor)

    def list_pending(self):
        sql = """
            SELECT
                r.`route_id`,
                r.`route_name`,
                COALESCE(t.`theme_name`, r.`requested_theme_name`, '未分类') AS `theme_name`,
                r.`requested_theme_name`,
                c.`city_name`,
                u.`username` AS `creator_name`,
                r.`description`,
                r.`create_time`,
                r.`total_distance`,
                r.`estimated_duration`
            FROM `Route` r
            LEFT JOIN `Theme` t ON r.`theme_id` = t.`theme_id`
            JOIN `City` c ON r.`city_id` = c.`city_id`
            JOIN `User` u ON r.`creator_id` = u.`user_id`
            WHERE r.`status` = 'pending'
            ORDER BY r.`create_time` DESC, r.`route_id` DESC
        """
        with get_cursor() as cursor:
            cursor.execute(sql)
            return cursor.fetchall()
