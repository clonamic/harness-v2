"""발주서 저장소."""
from gogan.domain.errors import NotFound
from gogan.domain.models import PoLine, PurchaseOrder


class OrdersRepo:
    def __init__(self, conn):
        self.conn = conn

    def add(self, order):
        """발주서와 줄을 넣는다. 줄이 없는 발주서는 만들지 않는다."""
        if not order.lines:
            raise ValueError("줄이 없는 발주서다")
        cursor = self.conn.execute(
            "INSERT INTO purchase_orders (supplier_id, status, created_at, expected_on) VALUES (?, ?, ?, ?)",
            (order.supplier_id, order.status, order.created_at, order.expected_on),
        )
        order.id = cursor.lastrowid
        for line in order.lines:
            self.add_line(order.id, line)
        return order

    def add_header(self, order):
        """머리만 넣는다. 줄은 add_line으로 따로 넣는다."""
        cursor = self.conn.execute(
            "INSERT INTO purchase_orders (supplier_id, status, created_at, expected_on) VALUES (?, ?, ?, ?)",
            (order.supplier_id, order.status, order.created_at, order.expected_on),
        )
        order.id = cursor.lastrowid
        return order

    def add_line(self, po_id, line):
        self.conn.execute("INSERT INTO po_lines (po_id, sku, qty, unit_cost) VALUES (?, ?, ?, ?)", (po_id, line.sku, line.qty, line.unit_cost))

    def get(self, po_id):
        row = self.conn.execute("SELECT id, supplier_id, status, created_at, expected_on FROM purchase_orders WHERE id = ?", (po_id,)).fetchone()
        if row is None:
            raise NotFound(f"없는 발주서다: {po_id}")
        return self._order(row)

    def list(self, status=None):
        if status is None:
            rows = self.conn.execute("SELECT id, supplier_id, status, created_at, expected_on FROM purchase_orders ORDER BY id")
        else:
            rows = self.conn.execute("SELECT id, supplier_id, status, created_at, expected_on FROM purchase_orders WHERE status = ? ORDER BY id", (status,))
        return [self._order(row) for row in rows.fetchall()]

    def set_status(self, po_id, status):
        self.get(po_id)
        self.conn.execute("UPDATE purchase_orders SET status = ? WHERE id = ?", (status, po_id))

    def open_skus(self):
        """아직 열려 있는 발주서에 든 SKU들."""
        rows = self.conn.execute(
            "SELECT DISTINCT l.sku FROM po_lines l JOIN purchase_orders p ON p.id = l.po_id WHERE p.status = 'open' ORDER BY l.sku"
        )
        return {row[0] for row in rows}

    def _order(self, row):
        lines = self.conn.execute("SELECT sku, qty, unit_cost FROM po_lines WHERE po_id = ? ORDER BY sku", (row["id"],))
        return PurchaseOrder(
            id=row["id"],
            supplier_id=row["supplier_id"],
            status=row["status"],
            created_at=row["created_at"],
            expected_on=row["expected_on"],
            lines=[PoLine(sku=line["sku"], qty=line["qty"], unit_cost=line["unit_cost"]) for line in lines],
        )
