import unittest
from datetime import date

from gogan.services import adjustments, receiving, reports, shipping
from tests.helpers import add_item, kst, memory_db


class ReportsTest(unittest.TestCase):
    def setUp(self):
        self.conn = memory_db()
        add_item(self.conn, "A-1", "녹차", unit_cost=4000)
        add_item(self.conn, "B-1", "커피", unit_cost=8000)
        receiving.receive(self.conn, "A-1", 50, at=kst("2026-10-20 11:00"))
        shipping.ship(self.conn, "A-1", 5, at=kst("2026-10-28 14:00"))
        receiving.receive(self.conn, "B-1", 20, at=kst("2026-11-02 11:00"))
        shipping.ship(self.conn, "A-1", 7, at=kst("2026-11-10 15:30"))
        shipping.ship(self.conn, "B-1", 2, at=kst("2026-11-10 16:00"))
        adjustments.adjust(self.conn, "A-1", -1, reason="파손", at=kst("2026-11-12 10:00"))
        shipping.ship(self.conn, "A-1", 3, at=kst("2026-12-03 13:00"))

    def tearDown(self):
        self.conn.close()

    def test_monthly_summary(self):
        rows = {row["sku"]: row for row in reports.monthly_summary(self.conn, 2026, 11)}
        self.assertEqual(rows["A-1"], {"sku": "A-1", "name": "녹차", "opening": 45, "in": 0, "out": 7, "adjust": -1, "closing": 37})
        self.assertEqual((rows["B-1"]["opening"], rows["B-1"]["in"], rows["B-1"]["closing"]), (0, 20, 18))

    def test_month_without_stock_or_movement_has_no_rows(self):
        self.assertEqual(reports.monthly_summary(self.conn, 2026, 9), [])

    def test_totals(self):
        self.assertEqual(reports.totals(reports.monthly_summary(self.conn, 2026, 11)), {"in": 20, "out": 9, "adjust": -1})

    def test_daily_summary(self):
        rows = {row["sku"]: row for row in reports.daily_summary(self.conn, date(2026, 11, 10))}
        self.assertEqual((rows["A-1"]["out"], rows["B-1"]["out"]), (7, 2))

    def test_stock_value(self):
        lines, total = reports.stock_value(self.conn)
        self.assertEqual(total, 34 * 4000 + 18 * 8000)
        self.assertEqual({line["sku"]: line["amount"] for line in lines}, {"A-1": 34 * 4000, "B-1": 18 * 8000})


if __name__ == "__main__":
    unittest.main()
