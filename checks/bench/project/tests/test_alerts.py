import unittest
from datetime import date

from gogan.services import alerts, receiving
from gogan.storage.items_repo import ItemsRepo
from tests.helpers import add_item, memory_db


class AlertsTest(unittest.TestCase):
    def setUp(self):
        self.conn = memory_db()

    def tearDown(self):
        self.conn.close()

    def test_low_stock_lists_items_under_the_reorder_point(self):
        add_item(self.conn, "A-1", "녹차", reorder_point=10)
        add_item(self.conn, "B-1", "커피", reorder_point=10)
        add_item(self.conn, "C-1", "상자")  # 재주문점이 없다
        receiving.receive(self.conn, "A-1", 4)
        receiving.receive(self.conn, "B-1", 30)
        rows = alerts.low_stock(self.conn)
        self.assertEqual(rows, [{"sku": "A-1", "name": "녹차", "stock": 4, "reorder_point": 10, "shortage": 6}])

    def test_stock_at_the_reorder_point_is_not_low(self):
        add_item(self.conn, "A-1", reorder_point=10)
        receiving.receive(self.conn, "A-1", 10)
        self.assertEqual(alerts.low_stock(self.conn), [])

    def test_archived_items_are_not_low(self):
        add_item(self.conn, "A-1", reorder_point=10)
        ItemsRepo(self.conn).set_archived("A-1")
        self.assertEqual(alerts.low_stock(self.conn), [])

    def test_expiring_lots(self):
        add_item(self.conn, "A-1", "녹차")
        receiving.receive(self.conn, "A-1", 5, lot_no="L1", expires_on="2026-11-20")
        receiving.receive(self.conn, "A-1", 5, lot_no="L2", expires_on="2027-06-30")
        rows = alerts.expiring_lots(self.conn, date(2026, 11, 10), within_days=14)
        self.assertEqual([(row["lot_no"], row["days_left"]) for row in rows], [("L1", 10)])

    def test_summary_line(self):
        self.assertEqual(alerts.summary_line(self.conn, date(2026, 11, 10)), "재고 부족 0건, 유통기한 임박 0건")


if __name__ == "__main__":
    unittest.main()
