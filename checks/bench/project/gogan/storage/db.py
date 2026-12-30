"""SQLite 연결과 트랜잭션."""
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from gogan.storage import migrations

MEMORY = ":memory:"


def connect(path):
    """연결만 연다. 표는 만들지 않는다."""
    if path != MEMORY:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, isolation_level=None)  # 트랜잭션은 transaction()으로 직접 연다
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def open_db(path=MEMORY):
    """연결을 열고 스키마를 최신으로 올린다."""
    conn = connect(path)
    migrations.migrate(conn)
    return conn


@contextmanager
def transaction(conn):
    """묶어서 쓰기. 안에서 오류가 나면 전부 되돌린다. 이미 트랜잭션 안이면 바깥 것에 얹힌다."""
    if conn.in_transaction:
        yield conn
        return
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield conn
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    else:
        conn.execute("COMMIT")


def scalar(conn, sql, params=()):
    """값 하나를 읽는다. 행이 없으면 None이다."""
    row = conn.execute(sql, params).fetchone()
    return None if row is None else row[0]


def table_names(conn):
    rows = conn.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name")
    return [row[0] for row in rows]
