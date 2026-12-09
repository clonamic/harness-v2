import unittest

from gogan.domain.errors import InsufficientStock, ValidationError
from gogan.services import adjustments, receiving
from gogan.storage.movements_repo import MovementsRepo
from tests.helpers import add_item, memory_db


class AdjustmentsTest(unittest.TestCase):
    def setUp(self):
        self.conn = memory_db()
        add_item(self.conn, "A-1")
        receiving.receive(self.conn, "A-1", 10)

    def tearDown(self):
        self.conn.close()

    def test_adjust_down_and_up(self):
        adjustments.adjust(self.conn, "A-1", -3, reason="파손")
        adjustments.adjust(self.conn, "A-1", 1, reason="실사")
        self.assertEqual(MovementsRepo(self.conn).stock_of("A-1"), 8)

    def test_reason_must_be_known(self):
        with self.assertRaises(ValidationError):
            adjustments.adjust(self.conn, "A-1", -1, reason="그냥")

    def test_cannot_go_below_zero(self):
        with self.assertRaises(InsufficientStock):
            adjustments.adjust(self.conn, "A-1", -11, reason="분실")

    def test_set_to_writes_only_the_difference(self):
        self.assertIsNone(adjustments.set_to(self.conn, "A-1", 10))
        movement = adjustments.set_to(self.conn, "A-1", 7)
        self.assertEqual((movement.qty, movement.ref), (-3, "실사"))


if __name__ == "__main__":
    unittest.main()
