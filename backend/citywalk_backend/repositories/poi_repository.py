from citywalk_backend.db.connection import get_cursor


class POIRepository:
    """Database access methods for POI-related queries."""

    def search(self, city_id=None, category_id=None, keyword=None):
        sql = """
            SELECT
                p.`poi_id`,
                p.`poi_name`,
                p.`city_id`,
                cat.`category_name`,
                c.`city_name`,
                p.`address`,
                p.`latitude`,
                p.`longitude`,
                p.`image_url`,
                ps.`route_count`
            FROM `POI` p
            JOIN `Category` cat ON p.`category_id` = cat.`category_id`
            JOIN `City` c ON p.`city_id` = c.`city_id`
            JOIN `POI_Stats` ps ON p.`poi_id` = ps.`poi_id`
            WHERE (%s IS NULL OR p.`city_id` = %s)
              AND (%s IS NULL OR p.`category_id` = %s)
              AND (%s IS NULL OR p.`poi_name` LIKE CONCAT('%%', %s, '%%'))
            ORDER BY ps.`route_count` DESC, p.`poi_name` ASC
        """
        with get_cursor() as cursor:
            cursor.execute(sql, (city_id, city_id, category_id, category_id, keyword, keyword))
            return cursor.fetchall()

    def list_by_category(self, category_id):
        sql = """
            SELECT
                p.`poi_id`,
                p.`poi_name`,
                cat.`category_name`,
                c.`city_name`,
                p.`address`,
                p.`image_url`
            FROM `POI` p
            JOIN `Category` cat ON p.`category_id` = cat.`category_id`
            JOIN `City` c ON p.`city_id` = c.`city_id`
            WHERE p.`category_id` = %s
            ORDER BY p.`poi_name` ASC
        """
        with get_cursor() as cursor:
            cursor.execute(sql, (category_id,))
            return cursor.fetchall()

    def get_detail(self, poi_id):
        sql = """
            SELECT
                p.`poi_id`,
                p.`poi_name`,
                p.`description`,
                p.`image_url`,
                pd.`cultural_story`,
                pd.`visit_tips`,
                pd.`opening_hours`
            FROM `POI` p
            LEFT JOIN `POI_Detail` pd ON p.`poi_id` = pd.`poi_id`
            WHERE p.`poi_id` = %s
        """
        with get_cursor() as cursor:
            cursor.execute(sql, (poi_id,))
            return cursor.fetchone()

