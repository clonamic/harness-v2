import unittest

from gogan.domain import reorder
from gogan.jobs import reorder_job
from gogan.services import receiving
from gogan.storage.orders_repo import OrdersRepo
from tests.helpers import add_item, add_supplier, memory_db


class ReorderRulesTest(unittest.TestCase):
    def test_needs_reorder_at_or_under_the_point(self):
        self.assertTrue(reorder.needs_reorder(10, 10))
        self.assertTrue(reorder.needs_reorder(0, 10))
        self.assertFalse(reorder.needs_reorder(11, 10))

    def test_items_without_a_point_are_not_managed(self):
        self.assertFalse(reorder.needs_reorder(0, 0))

    def test_suggested_qty_rounds_up_to_boxes(self):
        self.assertEqual(reorder.suggested_qty(40, 12), 48)
        self.assertEqual(reorder.suggested_qty(0, 12), 12)
        self.assertEqual(reorder.suggested_qty(5, 1), 5)


class ReorderJobTest(unittest.TestCase):
    def setUp(self):
        self.conn = memory_db()
        self.supplier = add_supplier(self.conn, "다원상회")
        add_item(self.conn, "A-1", "녹차", pack_size=12, reorder_point=24, reorder_qty=48, supplier_id=self.supplier.id, unit_cost=4000)
        add_item(self.conn, "B-1", "커피", reorder_point=10, reorder_qty=20)
        receiving.receive(self.conn, "A-1", 20)
        receiving.receive(self.conn, "B-1", 50)

    def tearDown(self):
        self.conn.close()

    def test_dry_run_only_suggests(self):
        result = reorder_job.run(self.conn)
        self.assertEqual([(row["sku"], row["qty"], row["supplier_name"]) for row in result["suggestions"]], [("A-1", 48, "다원상회")])
        self.assertEqual(result["orders"], [])
        self.assertEqual(OrdersRepo(self.conn).list(), [])

    def test_apply_creates_one_order_per_supplier(self):
        result = reorder_job.run(self.conn, dry_run=False)
        order = OrdersRepo(self.conn).get(result["orders"][0])
        self.assertEqual([(line.sku, line.qty, line.unit_cost) for line in order.lines], [("A-1", 48, 4000)])

    def test_apply_skips_items_already_on_order(self):
        reorder_job.run(self.conn, dry_run=False)
        self.assertEqual(reorder_job.run(self.conn, dry_run=False)["orders"], [])


if __name__ == "__main__":
    unittest.main()
