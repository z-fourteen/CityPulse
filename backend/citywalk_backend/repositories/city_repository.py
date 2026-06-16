from citywalk_backend.db.connection import get_cursor


class CityRepository:
    """Database access methods for city master data and city statistics."""

    def list_all(self):
        sql = """
            SELECT
                `city_id`,
                `city_name`,
                `province`,
                `region`,
                `pinyin_initial`,
                `latitude`,
                `longitude`,
                `description`
            FROM `City`
            ORDER BY `pinyin_initial` ASC, `city_name` ASC
        """
        with get_cursor() as cursor:
            cursor.execute(sql)
            return cursor.fetchall()

    def list_hot_by_published_routes(self, limit=12):
        sql = """
            SELECT
                c.`city_id`,
                c.`city_name`,
                c.`province`,
                c.`region`,
                c.`pinyin_initial`,
                COUNT(r.`route_id`) AS `route_count`,
                COALESCE(SUM(rs.`popularity_score`), 0) AS `popularity_score`
            FROM `City` c
            JOIN `Route` r ON c.`city_id` = r.`city_id`
            JOIN `Route_Stats` rs ON r.`route_id` = rs.`route_id`
            WHERE r.`status` = 'published'
            GROUP BY c.`city_id`, c.`city_name`, c.`province`, c.`region`, c.`pinyin_initial`
            ORDER BY `route_count` DESC, `popularity_score` DESC, c.`city_name` ASC
            LIMIT %s
        """
        with get_cursor() as cursor:
            cursor.execute(sql, (int(limit),))
            return cursor.fetchall()

    def list_by_user_published_routes(self, user_id):
        sql = """
            SELECT DISTINCT
                c.`city_id`,
                c.`city_name`,
                c.`province`,
                c.`region`,
                c.`pinyin_initial`
            FROM `City` c
            JOIN `Route` r ON c.`city_id` = r.`city_id`
            WHERE r.`creator_id` = %s
              AND r.`status` = 'published'
            ORDER BY c.`city_name` ASC
        """
        with get_cursor() as cursor:
            cursor.execute(sql, (user_id,))
            return cursor.fetchall()
