from pymysql.err import IntegrityError

from citywalk_backend.db.connection import get_cursor


class POIRepository:
    """Database access methods for POI-related queries."""

    def search(self, city_id=None, category_id=None, keyword=None, limit=None):
        conditions = []
        params = []
        if city_id is not None:
            conditions.append("p.`city_id` = %s")
            params.append(city_id)
        if category_id is not None:
            conditions.append("p.`category_id` = %s")
            params.append(category_id)
        if keyword:
            conditions.append("p.`poi_name` LIKE CONCAT('%%', %s, '%%')")
            params.append(keyword)

        where_sql = f"WHERE {' AND '.join(conditions)}" if conditions else ""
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
            {where_sql}
            ORDER BY ps.`route_count` DESC, p.`poi_name` ASC
        """.format(where_sql=where_sql)
        if limit is not None:
            sql += "\n LIMIT %s"
            params.append(max(1, int(limit)))
        with get_cursor() as cursor:
            cursor.execute(sql, tuple(params))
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

    def find_by_coordinates(self, latitude, longitude, cursor=None):
        sql = """
            SELECT
                p.`poi_id`,
                p.`poi_name`,
                p.`category_id`,
                p.`city_id`,
                cat.`category_name`,
                c.`city_name`,
                p.`address`,
                p.`latitude`,
                p.`longitude`,
                p.`description`,
                p.`image_url`
            FROM `POI` p
            JOIN `Category` cat ON p.`category_id` = cat.`category_id`
            JOIN `City` c ON p.`city_id` = c.`city_id`
            WHERE p.`latitude` = %s
              AND p.`longitude` = %s
            LIMIT 1
        """
        if cursor is not None:
            cursor.execute(sql, (latitude, longitude))
            return cursor.fetchone()
        with get_cursor() as managed_cursor:
            managed_cursor.execute(sql, (latitude, longitude))
            return managed_cursor.fetchone()

    def find_by_map_identity(self, city_id, poi_name, latitude, longitude, cursor=None):
        sql = """
            SELECT
                p.`poi_id`,
                p.`poi_name`,
                p.`category_id`,
                p.`city_id`,
                cat.`category_name`,
                c.`city_name`,
                p.`address`,
                p.`latitude`,
                p.`longitude`,
                p.`description`,
                p.`image_url`
            FROM `POI` p
            JOIN `Category` cat ON p.`category_id` = cat.`category_id`
            JOIN `City` c ON p.`city_id` = c.`city_id`
            WHERE p.`city_id` = %s
              AND p.`poi_name` = %s
              AND p.`latitude` = %s
              AND p.`longitude` = %s
            LIMIT 1
        """
        params = (city_id, poi_name, latitude, longitude)
        if cursor is not None:
            cursor.execute(sql, params)
            return cursor.fetchone()
        with get_cursor() as managed_cursor:
            managed_cursor.execute(sql, params)
            return managed_cursor.fetchone()

    def get_category_by_name(self, category_name, cursor=None):
        sql = """
            SELECT
                `category_id`,
                `category_name`
            FROM `Category`
            WHERE `category_name` = %s
            LIMIT 1
        """
        if cursor is not None:
            cursor.execute(sql, (category_name,))
            return cursor.fetchone()
        with get_cursor() as managed_cursor:
            managed_cursor.execute(sql, (category_name,))
            return managed_cursor.fetchone()

    def create_poi(
        self,
        poi_name,
        category_id,
        city_id,
        address,
        latitude,
        longitude,
        description=None,
        image_url=None,
        cursor=None,
    ):
        sql = """
            INSERT INTO `POI` (
                `poi_name`, `category_id`, `city_id`, `address`,
                `latitude`, `longitude`, `description`, `image_url`
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """
        params = (
            poi_name,
            category_id,
            city_id,
            address,
            latitude,
            longitude,
            description,
            image_url,
        )
        if cursor is not None:
            cursor.execute(sql, params)
            return cursor.lastrowid
        with get_cursor(commit=True) as managed_cursor:
            managed_cursor.execute(sql, params)
            return managed_cursor.lastrowid

    def find_or_create_from_map(
        self,
        city_id,
        poi_name,
        latitude,
        longitude,
        address,
        description=None,
        image_url=None,
        category_name=None,
        fallback_category_name="用户发现",
        cursor=None,
    ):
        if cursor is None:
            with get_cursor(commit=True) as managed_cursor:
                return self.find_or_create_from_map(
                    city_id=city_id,
                    poi_name=poi_name,
                    latitude=latitude,
                    longitude=longitude,
                    address=address,
                    description=description,
                    image_url=image_url,
                    category_name=category_name,
                    fallback_category_name=fallback_category_name,
                    cursor=managed_cursor,
                )

        existing = self.find_by_map_identity(city_id, poi_name, latitude, longitude, cursor=cursor)
        if existing:
            return existing["poi_id"]

        category = None
        if category_name:
            category = self.get_category_by_name(category_name, cursor=cursor)
        if not category:
            category = self.get_category_by_name(fallback_category_name, cursor=cursor)
        if not category:
            raise ValueError("Fallback category for discovered POIs is missing.")

        try:
            return self.create_poi(
                poi_name=poi_name,
                category_id=category["category_id"],
                city_id=city_id,
                address=address,
                latitude=latitude,
                longitude=longitude,
                description=description,
                image_url=image_url,
                cursor=cursor,
            )
        except IntegrityError:
            existing = self.find_by_map_identity(city_id, poi_name, latitude, longitude, cursor=cursor)
            if not existing:
                raise
            return existing["poi_id"]
