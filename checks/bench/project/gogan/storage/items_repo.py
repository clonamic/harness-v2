"""품목 저장소."""
from gogan.domain.errors import Duplicate, NotFound
from gogan.domain.models import Item
from gogan.util import timeutil

COLUMNS = "sku, name, unit, pack_size, reorder_point, reorder_qty, supplier_id, unit_cost, archived, created_at, updated_at"
EDITABLE = ("name", "unit", "pack_size", "reorder_point", "reorder_qty", "supplier_id", "unit_cost")


def _item(row):
    return Item(
        sku=row["sku"],
        name=row["name"],
        unit=row["unit"],
        pack_size=row["pack_size"],
        reorder_point=row["reorder_point"],
        reorder_qty=row["reorder_qty"],
        supplier_id=row["supplier_id"],
        unit_cost=row["unit_cost"],
        archived=bool(row["archived"]),
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


class ItemsRepo:
    """품목을 읽고 쓴다. sku는 정규화한 값(domain.sku.normalize_sku)으로 넘겨야 한다."""

    def __init__(self, conn):
        self.conn = conn

    def add(self, item):
        """새 품목을 넣는다. 같은 SKU가 있으면 Duplicate다."""
        if self.exists(item.sku):
            raise Duplicate(f"이미 있는 품목이다: {item.sku}")
        stamp = timeutil.to_storage(timeutil.now())
        item.created_at = item.created_at or stamp
        item.updated_at = item.updated_at or stamp
        self.conn.execute(
            f"INSERT INTO items ({COLUMNS}) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (item.sku, item.name, item.unit, item.pack_size, item.reorder_point, item.reorder_qty, item.supplier_id, item.unit_cost, int(item.archived), item.created_at, item.updated_at),
        )
        return item

    def exists(self, sku):
        return self.conn.execute("SELECT 1 FROM items WHERE sku = ?", (sku,)).fetchone() is not None

    def find(self, sku):
        """품목을 찾는다. 없으면 None이다."""
        row = self.conn.execute(f"SELECT {COLUMNS} FROM items WHERE sku = ?", (sku,)).fetchone()
        return _item(row) if row else None

    def get(self, sku):
        """품목을 찾는다. 없으면 NotFound다."""
        item = self.find(sku)
        if item is None:
            raise NotFound(f"없는 품목이다: {sku}")
        return item

    def list(self, *, archived=None, supplier_id=None):
        """품목 목록을 SKU순으로 돌려준다.

        archived가 None이면 전부, True면 보관한 것만, False면 보관하지 않은 것만이다.
        """
        clauses, params = [], []
        if archived is not None:
            clauses.append("archived = ?")
            params.append(int(archived))
        if supplier_id is not None:
            clauses.append("supplier_id = ?")
            params.append(supplier_id)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        rows = self.conn.execute(f"SELECT {COLUMNS} FROM items {where} ORDER BY name, sku", params)
        return [_item(row) for row in rows]

    def search(self, text):
        """SKU나 이름에 text가 든 품목. 보관한 것은 뺀다."""
        like = f"%{text.strip()}%"
        rows = self.conn.execute(f"SELECT {COLUMNS} FROM items WHERE archived = 0 AND (sku LIKE ? OR name LIKE ?) ORDER BY sku", (like, like))
        return [_item(row) for row in rows]

    def update(self, sku, **fields):
        """적힌 칸만 고친다. 고칠 수 없는 칸이 오면 ValueError다."""
        unknown = [name for name in fields if name not in EDITABLE]
        if unknown:
            raise ValueError(f"고칠 수 없는 칸이다: {', '.join(unknown)}")
        self.get(sku)
        if fields:
            assignments = ", ".join(f"{name} = ?" for name in fields)
            self.conn.execute(
                f"UPDATE items SET {assignments}, updated_at = ? WHERE sku = ?",
                (*fields.values(), timeutil.to_storage(timeutil.now()), sku),
            )
        return self.get(sku)

    def set_archived(self, sku, archived=True):
        self.get(sku)
        self.conn.execute("UPDATE items SET archived = ?, updated_at = ? WHERE sku = ?", (int(archived), timeutil.to_storage(timeutil.now()), sku))
        return self.get(sku)

    def count(self, *, archived=None):
        if archived is None:
            return self.conn.execute("SELECT COUNT(*) FROM items").fetchone()[0]
        return self.conn.execute("SELECT COUNT(*) FROM items WHERE archived = ?", (int(archived),)).fetchone()[0]
