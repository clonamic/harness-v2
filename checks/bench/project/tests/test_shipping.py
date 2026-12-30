import unittest

from gogan.domain.errors import ArchivedItem, InsufficientStock, ValidationError
from gogan.services import receiving, shipping
from gogan.storage.items_repo import ItemsRepo
from gogan.storage.lots_repo import LotsRepo
from gogan.storage.movements_repo import MovementsRepo
from tests.helpers import add_item, kst, memory_db


class ShippingTest(unittest.TestCase):
    def setUp(self):
        self.conn = memory_db()
        add_item(self.conn, "A-1", pack_size=12)
        add_item(self.conn, "B-1")
        receiving.receive(self.conn, "A-1", 30)

    def tearDown(self):
        self.conn.close()

    def stock(self, sku):
        return MovementsRepo(self.conn).stock_of(sku)

    def test_ship_takes_stock(self):
        movement = shipping.ship(self.conn, "A-1", 4, ref="SO-1", at=kst("2026-11-03 15:00"))
        self.assertEqual((movement.kind, movement.qty, movement.ref), ("out", 4, "SO-1"))
        self.assertEqual(self.stock("A-1"), 26)

    def test_ship_boxes(self):
        shipping.ship(self.conn, "A-1", 2, unit="BOX")
        self.assertEqual(self.stock("A-1"), 6)

    def test_cannot_ship_more_than_stock(self):
        with self.assertRaises(InsufficientStock) as caught:
            shipping.ship(self.conn, "A-1", 31)
        self.assertEqual((caught.exception.wanted, caught.exception.available), (31, 30))
        self.assertEqual(self.stock("A-1"), 30)

    def test_rejects_zero_and_negative(self):
        for qty in (0, -3):
            with self.subTest(qty=qty), self.assertRaises(ValidationError):
                shipping.ship(self.conn, "A-1", qty)

    def test_archived_items_do_not_ship(self):
        ItemsRepo(self.conn).set_archived("A-1")
        with self.assertRaises(ArchivedItem):
            shipping.ship(self.conn, "A-1", 1)

    def test_earliest_expiry_goes_first(self):
        receiving.receive(self.conn, "B-1", 5, lot_no="LATE", expires_on="2027-06-30")
        receiving.receive(self.conn, "B-1", 5, lot_no="SOON", expires_on="2027-01-31")
        shipping.ship(self.conn, "B-1", 7)
        lots = {lot.lot_no: lot.qty for lot in LotsRepo(self.conn).list_for_sku("B-1")}
        self.assertEqual(lots, {"LATE": 3, "SOON": 0})

    def test_ship_many_is_all_or_nothing(self):
        receiving.receive(self.conn, "B-1", 2)
        with self.assertRaises(InsufficientStock):
            shipping.ship_many(self.conn, [("A-1", 10), ("B-1", 3)])
        self.assertEqual((self.stock("A-1"), self.stock("B-1")), (30, 2))

    def test_can_ship(self):
        self.assertTrue(shipping.can_ship(self.conn, "A-1", 30))
        self.assertFalse(shipping.can_ship(self.conn, "A-1", 31))


if __name__ == "__main__":
    unittest.main()
