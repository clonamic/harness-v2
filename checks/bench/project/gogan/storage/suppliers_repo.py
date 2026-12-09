"""공급처 저장소."""
from gogan.domain.errors import Duplicate, NotFound
from gogan.domain.models import Supplier


def _supplier(row):
    return Supplier(id=row["id"], name=row["name"], lead_days=row["lead_days"], contact=row["contact"])


class SuppliersRepo:
    def __init__(self, conn):
        self.conn = conn

    def add(self, supplier):
        if self.find_by_name(supplier.name):
            raise Duplicate(f"이미 있는 공급처다: {supplier.name}")
        cursor = self.conn.execute(
            "INSERT INTO suppliers (name, lead_days, contact) VALUES (?, ?, ?)",
            (supplier.name, supplier.lead_days, supplier.contact),
        )
        supplier.id = cursor.lastrowid
        return supplier

    def find(self, supplier_id):
        row = self.conn.execute("SELECT id, name, lead_days, contact FROM suppliers WHERE id = ?", (supplier_id,)).fetchone()
        return _supplier(row) if row else None

    def get(self, supplier_id):
        supplier = self.find(supplier_id)
        if supplier is None:
            raise NotFound(f"없는 공급처다: {supplier_id}")
        return supplier

    def find_by_name(self, name):
        row = self.conn.execute("SELECT id, name, lead_days, contact FROM suppliers WHERE name = ?", (name.strip(),)).fetchone()
        return _supplier(row) if row else None

    def list(self):
        rows = self.conn.execute("SELECT id, name, lead_days, contact FROM suppliers ORDER BY id")
        return [_supplier(row) for row in rows]

    def names(self):
        """{id: 이름}."""
        return {row["id"]: row["name"] for row in self.conn.execute("SELECT id, name FROM suppliers")}
