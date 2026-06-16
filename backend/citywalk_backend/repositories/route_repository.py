from citywalk_backend.db.connection import get_cursor


class RouteRepository:
    """Database access methods for route-related queries."""

    def _execute_write(self, sql, params, cursor=None):
        if cursor is not None:
            cursor.execute(sql, params)
            return cursor.lastrowid or cursor.rowcount
        with get_cursor(commit=True) as managed_cursor:
            managed_cursor.execute(sql, params)
            return managed_cursor.lastrowid or managed_cursor.rowcount

    def list_published(self, city_id=None, theme_id=None, sort_by="hot"):
        order_sql = {
            "hot": "rs.`popularity_score` DESC, r.`create_time` DESC",
            "latest": "r.`create_time` DESC",
            "updated": "r.`update_time` DESC, r.`create_time` DESC, r.`route_id` DESC",
            "rating": "rs.`avg_rating` DESC, rs.`popularity_score` DESC",
        }.get(sort_by, "rs.`popularity_score` DESC, r.`create_time` DESC")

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
            JOIN `Route_Stats` rs ON r.`route_id` = rs.`route_id`
            WHERE r.`status` = 'published'
              AND (%s IS NULL OR r.`city_id` = %s)
              AND (%s IS NULL OR r.`theme_id` = %s)
            ORDER BY {order_sql}
        """
        with get_cursor() as cursor:
            cursor.execute(sql, (city_id, city_id, theme_id, theme_id))
            return cursor.fetchall()

    def get_detail(self, route_id):
        sql = """
            SELECT
                r.`route_id`,
                r.`route_name`,
                r.`creator_id`,
                t.`theme_name`,
                c.`city_name`,
                u.`username` AS `creator_name`,
                r.`description`,
                r.`cover_image_url`,
                r.`total_distance`,
                r.`estimated_duration`,
                rd.`detail_description`,
                rd.`cultural_background`,
                rd.`tips`,
                rs.`view_count`,
                rs.`collect_count`,
                rs.`review_count`,
                rs.`avg_rating`,
                rs.`popularity_score`
            FROM `Route` r
            JOIN `Theme` t ON r.`theme_id` = t.`theme_id`
            JOIN `City` c ON r.`city_id` = c.`city_id`
            JOIN `User` u ON r.`creator_id` = u.`user_id`
            JOIN `Route_Stats` rs ON r.`route_id` = rs.`route_id`
            LEFT JOIN `Route_Detail` rd ON r.`route_id` = rd.`route_id`
            WHERE r.`route_id` = %s
              AND r.`status` = 'published'
        """
        with get_cursor() as cursor:
            cursor.execute(sql, (route_id,))
            return cursor.fetchone()

    def get_route_for_permission(self, route_id):
        sql = """
            SELECT
                `route_id`,
                `creator_id`,
                `status`
            FROM `Route`
            WHERE `route_id` = %s
        """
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

    def list_by_creator(self, creator_id, published_only=False):
        status_filter = "AND r.`status` = 'published'" if published_only else ""
        sql = f"""
            SELECT
                r.`route_id`,
                r.`route_name`,
                t.`theme_name`,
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
            JOIN `Theme` t ON r.`theme_id` = t.`theme_id`
            JOIN `City` c ON r.`city_id` = c.`city_id`
            JOIN `Route_Stats` rs ON r.`route_id` = rs.`route_id`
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
                `route_name`, `theme_id`, `city_id`, `description`, `cover_image_url`,
                `creator_id`, `status`, `total_distance`, `estimated_duration`
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        return self._execute_write(
            sql,
            (
                route_name,
                theme_id,
                city_id,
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
                description,
                cover_image_url,
                total_distance,
                estimated_duration,
                route_id,
            ),
            cursor=cursor,
        )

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

