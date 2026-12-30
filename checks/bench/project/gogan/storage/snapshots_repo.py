"""일일 재고 스냅샷 저장소. 하루의 마감 재고를 품목별로 적어 둔다."""


class SnapshotsRepo:
    def __init__(self, conn):
        self.conn = conn

    def replace_day(self, day, stock):
        """그날의 스냅샷을 통째로 바꾼다. 같은 날을 다시 돌려도 결과가 같다. day는 YYYY-MM-DD다."""
        self.conn.execute("DELETE FROM snapshots WHERE day = ?", (day,))
        self.conn.executemany("INSERT INTO snapshots (day, sku, qty) VALUES (?, ?, ?)", [(day, sku, qty) for sku, qty in sorted(stock.items())])
        return len(stock)

    def for_day(self, day):
        """{sku: 수량}. 그날 스냅샷이 없으면 빈 딕셔너리다."""
        rows = self.conn.execute("SELECT sku, qty FROM snapshots WHERE day = ? ORDER BY sku", (day,))
        return {row["sku"]: row["qty"] for row in rows}

    def days(self):
        return [row[0] for row in self.conn.execute("SELECT DISTINCT day FROM snapshots ORDER BY day")]

    def latest_day(self):
        return self.conn.execute("SELECT MAX(day) FROM snapshots").fetchone()[0]

    def history(self, sku, limit=30):
        """품목 하나의 최근 스냅샷을 날짜순으로."""
        rows = self.conn.execute("SELECT day, qty FROM snapshots WHERE sku = ? ORDER BY day DESC LIMIT ?", (sku, limit)).fetchall()
        return [(row["day"], row["qty"]) for row in rows[::-1]]
