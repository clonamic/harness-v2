"""0.4까지 쓰던 저장 함수들. 행을 딕셔너리로 주고받는다.

새 코드는 items_repo, movements_repo, suppliers_repo를 쓴다. 이 모듈은 0.8에서 지운다.
아직 부르는 곳이 남아 있어서 두고 있다.
"""
from gogan.util import timeutil

ITEM_COLUMNS = ("sku", "name", "unit", "pack_size", "reorder_point", "reorder_qty", "supplier_id", "unit_cost")
DEFAULTS = {"unit": "EA", "pack_size": 1, "reorder_point": 0, "reorder_qty": 0, "supplier_id": None, "unit_cost": 0}


def _key(sku):
    return str(sku or "").strip().upper()


def _row(row):
    data = {name: row[name] for name in ITEM_COLUMNS}
    data["archived"] = bool(row["archived"])
    data["updated_at"] = row["updated_at"]
    return data


def fetch_item(conn, sku):
    """품목 하나를 딕셔너리로 돌려준다. 없으면 None이다."""
    row = conn.execute("SELECT * FROM items WHERE sku = ?", (_key(sku),)).fetchone()
    return _row(row) if row else None


def fetch_items(conn):
    """품목 목록을 딕셔너리로 돌려준다."""
    rows = conn.execute("SELECT * FROM items WHERE archived = 0 ORDER BY sku")
    return [_row(row) for row in rows]


def save_item(conn, data):
    """품목을 저장한다. 새로 넣었으면 True를 돌려준다."""
    sku = _key(data.get("sku"))
    stamp = timeutil.to_storage(timeutil.now())
    existing = conn.execute("SELECT 1 FROM items WHERE sku = ?", (sku,)).fetchone()
    if existing is None:
        values = {**DEFAULTS, **{name: data[name] for name in ITEM_COLUMNS if name in data and data[name] is not None}}
        conn.execute(
            "INSERT INTO items (sku, name, unit, pack_size, reorder_point, reorder_qty, supplier_id, unit_cost, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (sku, values["name"], values["unit"], values["pack_size"], values["reorder_point"], values["reorder_qty"], values["supplier_id"], values["unit_cost"], stamp, stamp),
        )
        return True
    changes = {name: data[name] for name in ITEM_COLUMNS[1:] if name in data and data[name] is not None}
    if changes:
        assignments = ", ".join(f"{name} = ?" for name in changes)
        conn.execute(f"UPDATE items SET {assignments}, updated_at = ? WHERE sku = ?", (*changes.values(), stamp, sku))
    return False


def stock_of(conn, sku):
    """품목 하나의 재고."""
    row = conn.execute(
        "SELECT COALESCE(SUM(CASE kind WHEN 'out' THEN -qty ELSE qty END), 0) FROM movements WHERE sku = ?",
        (_key(sku),),
    ).fetchone()
    return row[0]


def stock_table(conn):
    """재고를 {sku: 수량}으로 돌려준다."""
    rows = conn.execute(
        """
        SELECT i.sku AS sku, COALESCE(SUM(CASE m.kind WHEN 'out' THEN -m.qty ELSE m.qty END), 0) AS qty
        FROM items i LEFT JOIN movements m ON m.sku = i.sku
        WHERE i.archived = 0
        GROUP BY i.sku ORDER BY i.sku
        """
    )
    return {row["sku"]: row["qty"] for row in rows}


def supplier_name(conn, supplier_id):
    """공급처 이름."""
    if supplier_id is None:
        return ""
    row = conn.execute("SELECT name FROM suppliers WHERE id = ?", (supplier_id,)).fetchone()
    return row[0] if row else ""
