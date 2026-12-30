import unittest

from gogan.domain.models import Movement
from gogan.storage.movements_repo import MovementsRepo
from tests.helpers import add_item, memory_db


class MovementsRepoTest(unittest.TestCase):
    def setUp(self):
        self.conn = memory_db()
        self.repo = MovementsRepo(self.conn)
        add_item(self.conn, "A-1")
        add_item(self.conn, "A-2")
        for sku, kind, qty, at in (
            ("A-1", "in", 30, "2026-11-02T01:00:00Z"),
            ("A-1", "out", 4, "2026-11-03T02:00:00Z"),
            ("A-1", "adjust", -1, "2026-11-04T03:00:00Z"),
            ("A-2", "in", 10, "2026-11-04T04:00:00Z"),
        ):
            self.repo.add(Movement(sku=sku, kind=kind, qty=qty, occurred_at=at))

    def tearDown(self):
        self.conn.close()

    def test_stock_is_the_sum_of_movements(self):
        self.assertEqual(self.repo.stock_of("A-1"), 25)
        self.assertEqual(self.repo.stock_of("A-2"), 10)
        self.assertEqual(self.repo.stock_of("NOPE"), 0)
        self.assertEqual(self.repo.stock_all(), {"A-1": 25, "A-2": 10})

    def test_stock_before(self):
        self.assertEqual(self.repo.stock_before("2026-11-04T00:00:00Z"), {"A-1": 26})

    def test_list_between_is_half_open(self):
        rows = self.repo.list_between("2026-11-03T02:00:00Z", "2026-11-04T04:00:00Z")
        self.assertEqual([(row.sku, row.kind) for row in rows], [("A-1", "out"), ("A-1", "adjust")])

    def test_list_for_sku_limit_keeps_the_latest(self):
        rows = self.repo.list_for_sku("A-1", limit=2)
        self.assertEqual([row.kind for row in rows], ["out", "adjust"])

    def test_totals_between(self):
        totals = self.repo.totals_between("2026-11-01T00:00:00Z", "2026-12-01T00:00:00Z")
        self.assertEqual(totals["A-1"], {"in": 30, "out": 4, "adjust": -1})

    def test_signed(self):
        self.assertEqual(Movement(sku="A-1", kind="out", qty=4, occurred_at="").signed, -4)
        self.assertEqual(Movement(sku="A-1", kind="adjust", qty=-1, occurred_at="").signed, -1)


if __name__ == "__main__":
    unittest.main()
