"""Подключение к SQLite."""
import sqlite3

from .config import DB_PATH


def get_conn():
    # check_same_thread=False: FastAPI выполняет зависимость и endpoint
    # в разных потоках пула; соединение всё равно обслуживает один запрос
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()
