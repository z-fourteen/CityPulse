from citywalk_backend.db.connection import get_cursor


class UserRepository:
    """Database access methods for user-related queries."""

    def get_by_username(self, username):
        sql = """
            SELECT
                `user_id`, `username`, `password`, `phone_number`, `avatar_url`,
                `role`, `register_time`, `last_login`
            FROM `User`
            WHERE `username` = %s
        """
        with get_cursor() as cursor:
            cursor.execute(sql, (username,))
            return cursor.fetchone()

    def create(self, username, password, phone_number, role="user"):
        sql = """
            INSERT INTO `User` (`username`, `password`, `phone_number`, `role`)
            VALUES (%s, %s, %s, %s)
        """
        with get_cursor(commit=True) as cursor:
            cursor.execute(sql, (username, password, phone_number, role))
            return cursor.lastrowid

    def update_last_login(self, user_id):
        sql = """
            UPDATE `User`
            SET `last_login` = CURRENT_TIMESTAMP
            WHERE `user_id` = %s
        """
        with get_cursor(commit=True) as cursor:
            cursor.execute(sql, (user_id,))
            return cursor.rowcount

    def update_avatar(self, user_id, avatar_url):
        sql = """
            UPDATE `User`
            SET `avatar_url` = %s
            WHERE `user_id` = %s
        """
        with get_cursor(commit=True) as cursor:
            cursor.execute(sql, (avatar_url, user_id))
            return cursor.rowcount

