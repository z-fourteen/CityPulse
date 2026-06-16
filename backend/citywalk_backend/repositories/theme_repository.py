from citywalk_backend.db.connection import get_cursor


class ThemeRepository:
    """Database access methods for route theme master data."""

    def list_all(self):
        sql = """
            SELECT
                `theme_id`,
                `theme_name`,
                `theme_description`
            FROM `Theme`
            ORDER BY `theme_id` ASC
        """
        with get_cursor() as cursor:
            cursor.execute(sql)
            return cursor.fetchall()
