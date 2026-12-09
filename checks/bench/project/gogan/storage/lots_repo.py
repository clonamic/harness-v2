"""로트 저장소. 로트는 같은 날 들어온 한 묶음이고 유통기한을 가진다."""
from gogan.domain.models import Lot

COLUMNS = "id, sku, lot_no, qty, expires_on"


def _lot(row):
    return Lot(id=row["id"], sku=row["sku"], lot_no=row["lot_no"], qty=row["qty"], expires_on=row["expires_on"])


class LotsRepo:
    def __init__(self, conn):
        self.conn = conn

    def find(self, sku, lot_no):
        row = self.conn.execute(f"SELECT {COLUMNS} FROM lots WHERE sku = ? AND lot_no = ?", (sku, lot_no)).fetchone()
        return _lot(row) if row else None

    def add_qty(self, sku, lot_no, qty, expires_on=None):
        """로트에 수량을 더한다. 없는 로트면 만든다. 유통기한은 처음 적힌 것을 지킨다."""
        lot = self.find(sku, lot_no)
        if lot is None:
            cursor = self.conn.execute("INSERT INTO lots (sku, lot_no, qty, expires_on) VALUES (?, ?, ?, ?)", (sku, lot_no, qty, expires_on))
            return Lot(id=cursor.lastrowid, sku=sku, lot_no=lot_no, qty=qty, expires_on=expires_on)
        self.conn.execute("UPDATE lots SET qty = qty + ? WHERE id = ?", (qty, lot.id))
        lot.qty += qty
        return lot

    def take(self, lot_id, qty):
        self.conn.execute("UPDATE lots SET qty = qty - ? WHERE id = ?", (qty, lot_id))

    def open_lots(self, sku):
        """수량이 남은 로트를 유통기한이 빠른 순으로 돌려준다. 유통기한이 없는 로트는 맨 뒤다."""
        rows = self.conn.execute(
            f"SELECT {COLUMNS} FROM lots WHERE sku = ? AND qty > 0 ORDER BY expires_on IS NULL, expires_on, id",
            (sku,),
        )
        return [_lot(row) for row in rows]

    def expiring_until(self, day):
        """day(YYYY-MM-DD)까지 유통기한이 오는, 수량이 남은 로트."""
        rows = self.conn.execute(
            f"SELECT {COLUMNS} FROM lots WHERE qty > 0 AND expires_on IS NOT NULL AND expires_on <= ? ORDER BY expires_on, sku, id",
            (day,),
        )
        return [_lot(row) for row in rows]

    def list_for_sku(self, sku):
        rows = self.conn.execute(f"SELECT {COLUMNS} FROM lots WHERE sku = ? ORDER BY id", (sku,))
        return [_lot(row) for row in rows]
