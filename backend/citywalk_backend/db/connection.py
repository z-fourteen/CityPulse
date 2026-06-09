from contextlib import contextmanager

import pymysql
from pymysql.cursors import DictCursor

from citywalk_backend.core.config import db_config


def get_connection():
    return pymysql.connect(
        host=db_config.host,
        port=db_config.port,
        user=db_config.user,
        password=db_config.password,
        database=db_config.database,
        charset=db_config.charset,
        cursorclass=DictCursor,
        autocommit=False,
    )


def ping_database() -> bool:
    connection = get_connection()
    try:
        connection.ping(reconnect=True)
        return True
    finally:
        connection.close()


@contextmanager
def get_cursor(commit: bool = False):
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            yield cursor
        if commit:
            connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

