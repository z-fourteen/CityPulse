from app.db.connection import get_cursor


class RouteRepository:
    """Database access methods for route-related queries."""

    def list_published(self, city_id=None, theme_id=None, sort_by="hot"):
        order_sql = {
            "hot": "rs.`popularity_score` DESC, r.`create_time` DESC",
            "latest": "r.`create_time` DESC",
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

    def add_view_log(self, route_id, user_id=None, ip_address=None):
        sql = """
            INSERT INTO `Route_View_Log` (`route_id`, `user_id`, `ip_address`)
            VALUES (%s, %s, %s)
        """
        with get_cursor(commit=True) as cursor:
            cursor.execute(sql, (route_id, user_id, ip_address))
            return cursor.rowcount
