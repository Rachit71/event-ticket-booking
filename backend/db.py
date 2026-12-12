from contextlib import contextmanager
import os
import mysql.connector
from .config import required

@contextmanager
def transaction():
    connection = mysql.connector.connect(
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=required("DB_USER"),
        password=required("DB_PASSWORD"),
        database=required("DB_NAME"),
        connection_timeout=5,
        time_zone="+00:00",
    )
    cursor = connection.cursor(dictionary=True)
    try:
        yield cursor
        connection.commit()
    except BaseException:
        connection.rollback()
        raise
    finally:
        cursor.close()
        connection.close()
