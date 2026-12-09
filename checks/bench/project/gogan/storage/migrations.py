"""스키마 올리기.

DB 파일의 버전은 PRAGMA user_version에 적는다. 단계는 번호순으로 한 번씩만 돈다.
스키마를 바꿀 때는 아래 목록 끝에 단계를 더한다. 이미 나간 단계는 고치지 않는다.
이미 쓰고 있는 DB 파일은 그 단계부터 이어서 올라간다.
"""
from gogan.storage import schema


def _lots(conn):
    conn.executescript(
        """
        CREATE TABLE lots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sku TEXT NOT NULL REFERENCES items(sku),
            lot_no TEXT NOT NULL,
            qty INTEGER NOT NULL DEFAULT 0,
            expires_on TEXT,
            UNIQUE (sku, lot_no)
        );
        ALTER TABLE movements ADD COLUMN lot_id INTEGER REFERENCES lots(id);
        """
    )


def _snapshots(conn):
    conn.executescript(
        """
        CREATE TABLE snapshots (
            day TEXT NOT NULL,
            sku TEXT NOT NULL,
            qty INTEGER NOT NULL,
            PRIMARY KEY (day, sku)
        );
        """
    )


def _purchase_orders(conn):
    conn.executescript(
        """
        CREATE TABLE purchase_orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            supplier_id INTEGER NOT NULL REFERENCES suppliers(id),
            status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'received', 'cancelled')),
            created_at TEXT NOT NULL,
            expected_on TEXT
        );
        CREATE TABLE po_lines (
            po_id INTEGER NOT NULL REFERENCES purchase_orders(id) ON DELETE CASCADE,
            sku TEXT NOT NULL REFERENCES items(sku),
            qty INTEGER NOT NULL,
            unit_cost INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY (po_id, sku)
        );
        """
    )


def _archived(conn):
    conn.executescript("ALTER TABLE items ADD COLUMN archived INTEGER NOT NULL DEFAULT 0;")


# (버전, 설명, 단계). 버전 1은 처음 만드는 표다.
MIGRATIONS = [
    (1, "처음 표", lambda conn: conn.executescript(schema.BASE)),
    (2, "로트와 유통기한", _lots),
    (3, "일일 재고 스냅샷", _snapshots),
    (4, "발주서", _purchase_orders),
    (5, "품목 보관 표시", _archived),
]
LATEST = MIGRATIONS[-1][0]


def current_version(conn):
    return conn.execute("PRAGMA user_version").fetchone()[0]


def pending(conn):
    """아직 돌지 않은 단계들."""
    version = current_version(conn)
    return [step for step in MIGRATIONS if step[0] > version]


def migrate(conn):
    """돌지 않은 단계를 차례로 돌린다. 돈 단계의 버전 목록을 돌려준다."""
    done = []
    for version, _description, step in pending(conn):
        step(conn)
        conn.execute(f"PRAGMA user_version = {int(version)}")
        done.append(version)
    return done
