from citywalk_backend.db.connection import get_cursor


class ReviewRepository:
    """Database access methods for review-related queries."""

    def list_by_route(self, route_id, limit=None, offset=0):
        sql = """
            SELECT
                rev.`review_id`,
                rev.`rating`,
                rev.`comment`,
                rev.`review_time`,
                u.`username`
            FROM `Review` rev
            JOIN `User` u ON rev.`user_id` = u.`user_id`
            WHERE rev.`route_id` = %s
            ORDER BY rev.`review_time` DESC
        """
        params = [route_id]
        if limit is not None:
            sql += "\n LIMIT %s OFFSET %s"
            params.extend((int(limit), max(0, int(offset))))
        with get_cursor() as cursor:
            cursor.execute(sql, tuple(params))
            return cursor.fetchall()

    def upsert(self, route_id, user_id, rating, comment):
        sql = """
            INSERT INTO `Review` (`route_id`, `user_id`, `rating`, `comment`)
            VALUES (%s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                `rating` = VALUES(`rating`),
                `comment` = VALUES(`comment`),
                `review_time` = CURRENT_TIMESTAMP
        """
        with get_cursor(commit=True) as cursor:
            cursor.execute(sql, (route_id, user_id, rating, comment))
            return cursor.rowcount

