from contextlib import contextmanager

from citywalk_backend.db.connection import get_connection


@contextmanager
def transaction():
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            yield cursor
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

