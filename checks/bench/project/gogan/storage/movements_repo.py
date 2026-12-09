"""입출고 저장소. 재고는 따로 적어 두지 않고 입출고 기록을 더해서 구한다."""
from gogan.domain.models import Movement

COLUMNS = "id, sku, kind, qty, occurred_at, ref, note, lot_id"
SIGNED = "CASE kind WHEN 'out' THEN -qty ELSE qty END"


def _movement(row):
    return Movement(
        id=row["id"],
        sku=row["sku"],
        kind=row["kind"],
        qty=row["qty"],
        occurred_at=row["occurred_at"],
        ref=row["ref"],
        note=row["note"],
        lot_id=row["lot_id"],
    )


class MovementsRepo:
    def __init__(self, conn):
        self.conn = conn

    def add(self, movement):
        """기록 한 건을 넣고 id를 채워 돌려준다. 검사는 하지 않는다. 검사는 services가 한다."""
        cursor = self.conn.execute(
            "INSERT INTO movements (sku, kind, qty, occurred_at, ref, note, lot_id) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (movement.sku, movement.kind, movement.qty, movement.occurred_at, movement.ref, movement.note, movement.lot_id),
        )
        movement.id = cursor.lastrowid
        return movement

    def get(self, movement_id):
        row = self.conn.execute(f"SELECT {COLUMNS} FROM movements WHERE id = ?", (movement_id,)).fetchone()
        return _movement(row) if row else None

    def list_between(self, start, end, *, sku=None, kind=None):
        """start 이상 end 미만의 기록을 시각순으로 돌려준다. start와 end는 저장 문자열이다."""
        clauses, params = ["occurred_at >= ?", "occurred_at < ?"], [start, end]
        if sku is not None:
            clauses.append("sku = ?")
            params.append(sku)
        if kind is not None:
            clauses.append("kind = ?")
            params.append(kind)
        rows = self.conn.execute(f"SELECT {COLUMNS} FROM movements WHERE {' AND '.join(clauses)} ORDER BY occurred_at, id", params)
        return [_movement(row) for row in rows]

    def list_for_sku(self, sku, limit=None):
        """품목 하나의 기록을 오래된 것부터 돌려준다. limit이 있으면 가장 최근 limit건만이다."""
        if limit is None:
            rows = self.conn.execute(f"SELECT {COLUMNS} FROM movements WHERE sku = ? ORDER BY occurred_at, id", (sku,)).fetchall()
        else:
            rows = self.conn.execute(f"SELECT {COLUMNS} FROM movements WHERE sku = ? ORDER BY occurred_at DESC, id DESC LIMIT ?", (sku, limit)).fetchall()
            rows = rows[::-1]
        return [_movement(row) for row in rows]

    def stock_of(self, sku):
        """품목 하나의 지금 재고. 기록이 없으면 0이다."""
        return self.conn.execute(f"SELECT COALESCE(SUM({SIGNED}), 0) FROM movements WHERE sku = ?", (sku,)).fetchone()[0]

    def stock_all(self):
        """모든 품목의 지금 재고를 {sku: 수량}으로 돌려준다."""
        rows = self.conn.execute(f"SELECT sku, SUM({SIGNED}) AS qty FROM movements GROUP BY sku ORDER BY sku")
        return {row["sku"]: row["qty"] for row in rows}

    def stock_before(self, cutoff):
        """cutoff(저장 문자열) 전까지의 재고. 그 시각의 기록은 들지 않는다."""
        rows = self.conn.execute(f"SELECT sku, SUM({SIGNED}) AS qty FROM movements WHERE occurred_at < ? GROUP BY sku ORDER BY sku", (cutoff,))
        return {row["sku"]: row["qty"] for row in rows}

    def totals_between(self, start, end):
        """기간 안의 품목별 입고, 출고, 조정 합계. {sku: {"in": n, "out": n, "adjust": n}}."""
        rows = self.conn.execute(
            "SELECT sku, kind, SUM(qty) AS qty FROM movements WHERE occurred_at >= ? AND occurred_at < ? GROUP BY sku, kind",
            (start, end),
        )
        totals = {}
        for row in rows:
            totals.setdefault(row["sku"], {"in": 0, "out": 0, "adjust": 0})[row["kind"]] = row["qty"]
        return totals

    def out_qty_between(self, sku, start, end):
        """기간 안에 나간 수량."""
        return self.conn.execute(
            "SELECT COALESCE(SUM(qty), 0) FROM movements WHERE sku = ? AND kind = 'out' AND occurred_at >= ? AND occurred_at < ?",
            (sku, start, end),
        ).fetchone()[0]

    def last_moved_at(self, sku):
        """마지막으로 움직인 시각. 기록이 없으면 None이다."""
        return self.conn.execute("SELECT MAX(occurred_at) FROM movements WHERE sku = ?", (sku,)).fetchone()[0]

    def count(self):
        return self.conn.execute("SELECT COUNT(*) FROM movements").fetchone()[0]
