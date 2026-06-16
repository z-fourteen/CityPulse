from citywalk_backend.db.connection import get_cursor
from citywalk_backend.repositories.stats_repository import StatsRepository


class CollectionRepository:
    """Database access methods for collection-related queries."""

    def __init__(self, stats_repository=None):
        self.stats_repository = stats_repository or StatsRepository()

    def list_by_user(self, user_id):
        stats_table = self.stats_repository.route_stats_table_name()
        sql = """
            SELECT
                r.`route_id`,
                r.`route_name`,
                t.`theme_name`,
                c.`city_name`,
                uc.`collect_time`,
                r.`cover_image_url`,
                r.`total_distance`,
                r.`estimated_duration`,
                rs.`avg_rating`,
                rs.`popularity_score`
            FROM `User_Collection` uc
            JOIN `Route` r ON uc.`route_id` = r.`route_id`
            JOIN `Theme` t ON r.`theme_id` = t.`theme_id`
            JOIN `City` c ON r.`city_id` = c.`city_id`
            JOIN `{stats_table}` rs ON r.`route_id` = rs.`route_id`
            WHERE uc.`user_id` = %s
              AND r.`status` = 'published'
            ORDER BY uc.`collect_time` DESC
        """.format(stats_table=stats_table)
        with get_cursor() as cursor:
            cursor.execute(sql, (user_id,))
            return cursor.fetchall()

    def is_collected(self, user_id, route_id):
        sql = """
            SELECT 1 AS `exists_flag`
            FROM `User_Collection`
            WHERE `user_id` = %s
              AND `route_id` = %s
            LIMIT 1
        """
        with get_cursor() as cursor:
            cursor.execute(sql, (user_id, route_id))
            return cursor.fetchone() is not None

    def add(self, user_id, route_id):
        sql = """
            INSERT INTO `User_Collection` (`user_id`, `route_id`)
            VALUES (%s, %s)
        """
        with get_cursor(commit=True) as cursor:
            cursor.execute(sql, (user_id, route_id))
            return cursor.rowcount

    def remove(self, user_id, route_id):
        sql = """
            DELETE FROM `User_Collection`
            WHERE `user_id` = %s
              AND `route_id` = %s
        """
        with get_cursor(commit=True) as cursor:
            cursor.execute(sql, (user_id, route_id))
            return cursor.rowcount
