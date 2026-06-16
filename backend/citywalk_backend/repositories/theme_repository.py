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

    def get_by_name(self, theme_name, cursor=None):
        sql = """
            SELECT
                `theme_id`,
                `theme_name`,
                `theme_description`
            FROM `Theme`
            WHERE `theme_name` = %s
            LIMIT 1
        """
        if cursor is not None:
            cursor.execute(sql, (theme_name,))
            return cursor.fetchone()
        with get_cursor() as managed_cursor:
            managed_cursor.execute(sql, (theme_name,))
            return managed_cursor.fetchone()

    def create_theme(self, theme_name, theme_description=None, cursor=None):
        sql = """
            INSERT INTO `Theme` (`theme_name`, `theme_description`)
            VALUES (%s, %s)
        """
        if cursor is not None:
            cursor.execute(sql, (theme_name, theme_description))
            return cursor.lastrowid
        with get_cursor(commit=True) as managed_cursor:
            managed_cursor.execute(sql, (theme_name, theme_description))
            return managed_cursor.lastrowid
