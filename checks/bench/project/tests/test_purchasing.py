import unittest

from gogan.domain.errors import NotFound, ValidationError
from gogan.services import purchasing
from gogan.storage.movements_repo import MovementsRepo
from gogan.storage.orders_repo import OrdersRepo
from tests.helpers import add_item, add_supplier, kst, memory_db


class PurchasingTest(unittest.TestCase):
    def setUp(self):
        self.conn = memory_db()
        self.supplier = add_supplier(self.conn, "다원상회", lead_days=5)
        add_item(self.conn, "A-1", unit_cost=4000)
        add_item(self.conn, "A-2", unit_cost=5000)

    def tearDown(self):
        self.conn.close()

    def test_create_po(self):
        order = purchasing.create_po(self.conn, self.supplier.id, [("a-1", 24), ("A-2", 12)], now=kst("2026-11-03 10:00"))
        self.assertEqual((order.status, order.expected_on, order.total), ("open", "2026-11-08", 24 * 4000 + 12 * 5000))

    def test_create_po_is_all_or_nothing(self):
        with self.assertRaises(NotFound):
            purchasing.create_po(self.conn, self.supplier.id, [("A-1", 24), ("NOPE", 1)])
        self.assertEqual(OrdersRepo(self.conn).list(), [])

    def test_create_po_rejects_empty_and_zero(self):
        with self.assertRaises(ValidationError):
            purchasing.create_po(self.conn, self.supplier.id, [])
        with self.assertRaises(ValidationError):
            purchasing.create_po(self.conn, self.supplier.id, [("A-1", 0)])

    def test_receive_po_moves_stock_and_closes(self):
        order = purchasing.create_po(self.conn, self.supplier.id, [("A-1", 24)])
        received = purchasing.receive_po(self.conn, order.id)
        self.assertEqual(received.status, "received")
        self.assertEqual(MovementsRepo(self.conn).stock_of("A-1"), 24)
        with self.assertRaises(ValidationError):
            purchasing.receive_po(self.conn, order.id)

    def test_cancel(self):
        order = purchasing.create_po(self.conn, self.supplier.id, [("A-1", 24)])
        self.assertEqual(purchasing.cancel_po(self.conn, order.id).status, "cancelled")
        self.assertEqual(OrdersRepo(self.conn).open_skus(), set())


if __name__ == "__main__":
    unittest.main()
