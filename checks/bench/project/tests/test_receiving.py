import unittest

from gogan.domain.errors import ArchivedItem, NotFound, ValidationError
from gogan.services import receiving
from gogan.storage.items_repo import ItemsRepo
from gogan.storage.lots_repo import LotsRepo
from gogan.storage.movements_repo import MovementsRepo
from tests.helpers import add_item, kst, memory_db


class ReceivingTest(unittest.TestCase):
    def setUp(self):
        self.conn = memory_db()
        add_item(self.conn, "A-1", pack_size=12)

    def tearDown(self):
        self.conn.close()

    def test_receive_adds_stock(self):
        movement = receiving.receive(self.conn, "a-1", 5, at=kst("2026-11-03 10:00"))
        self.assertEqual((movement.kind, movement.qty, movement.occurred_at), ("in", 5, "2026-11-03T01:00:00Z"))
        self.assertEqual(MovementsRepo(self.conn).stock_of("A-1"), 5)

    def test_boxes_become_units(self):
        receiving.receive(self.conn, "A-1", 3, unit="BOX")
        self.assertEqual(MovementsRepo(self.conn).stock_of("A-1"), 36)

    def test_lot_keeps_its_first_expiry(self):
        receiving.receive(self.conn, "A-1", 10, lot_no="L1", expires_on="2027-01-31")
        receiving.receive(self.conn, "A-1", 5, lot_no="L1", expires_on="2027-03-31")
        lot = LotsRepo(self.conn).find("A-1", "L1")
        self.assertEqual((lot.qty, lot.expires_on), (15, "2027-01-31"))

    def test_rejects_bad_input(self):
        with self.assertRaises(ValidationError):
            receiving.receive(self.conn, "A-1", 0)
        with self.assertRaises(ValidationError):
            receiving.receive(self.conn, "A-1", 5, expires_on="2027-01-31")
        with self.assertRaises(ValidationError):
            receiving.receive(self.conn, "A-1", 5, lot_no="L1", expires_on="내년")
        with self.assertRaises(NotFound):
            receiving.receive(self.conn, "NOPE", 5)

    def test_archived_items_take_no_stock(self):
        ItemsRepo(self.conn).set_archived("A-1")
        with self.assertRaises(ArchivedItem):
            receiving.receive(self.conn, "A-1", 5)

    def test_receive_many_is_all_or_nothing(self):
        with self.assertRaises(NotFound):
            receiving.receive_many(self.conn, [("A-1", 5), ("NOPE", 1)])
        self.assertEqual(MovementsRepo(self.conn).stock_of("A-1"), 0)


if __name__ == "__main__":
    unittest.main()
