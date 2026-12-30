import json
import tempfile
import unittest
from pathlib import Path

from tests.helpers import run_cli


class CliTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.db = Path(self.folder.name) / "test.db"

    def tearDown(self):
        self.folder.cleanup()

    def run_ok(self, *argv):
        code, out, err = run_cli(self.db, *argv)
        self.assertEqual(code, 0, err)
        return out

    def test_item_add_list_show(self):
        self.run_ok("item", "add", "a-1", "녹차", "--pack-size", "12", "--reorder-point", "24")
        items = json.loads(self.run_ok("item", "list", "--json"))
        self.assertEqual([(item["sku"], item["pack_size"], item["stock"]) for item in items], [("A-1", 12, 0)])
        self.assertIn("녹차", self.run_ok("item", "show", "A-1"))

    def test_receive_ship_and_history(self):
        self.run_ok("item", "add", "A-1", "녹차", "--pack-size", "12")
        self.run_ok("stock", "receive", "A-1", "2BOX", "--at", "2026-11-02 10:00")
        self.assertIn("재고 19", self.run_ok("stock", "ship", "A-1", "5", "--ref", "SO-1", "--at", "2026-11-03 14:00"))
        history = json.loads(self.run_ok("stock", "history", "A-1", "--json"))
        self.assertEqual([(row["kind"], row["qty"]) for row in history], [("in", 24), ("out", 5)])
        self.assertEqual(json.loads(self.run_ok("stock", "show", "A-1", "--json")), [{"sku": "A-1", "name": "녹차", "stock": 19}])

    def test_errors_exit_with_one(self):
        code, _out, err = run_cli(self.db, "stock", "ship", "NOPE", "1")
        self.assertEqual(code, 1)
        self.assertIn("없는 품목", err)

    def test_usage_errors_exit_with_two(self):
        self.assertEqual(run_cli(self.db, "stock", "adjust", "A-1", "3")[0], 2)

    def test_archived_items_leave_the_list(self):
        self.run_ok("item", "add", "A-1", "녹차")
        self.run_ok("item", "archive", "A-1")
        self.assertEqual(json.loads(self.run_ok("item", "list", "--json")), [])
        self.assertEqual(len(json.loads(self.run_ok("item", "list", "--all", "--json"))), 1)

    def test_monthly_report(self):
        self.run_ok("item", "add", "A-1", "녹차")
        self.run_ok("stock", "receive", "A-1", "30", "--at", "2026-11-02 10:00")
        self.run_ok("stock", "ship", "A-1", "4", "--at", "2026-11-10 15:00")
        report = json.loads(self.run_ok("report", "monthly", "2026-11", "--json"))
        self.assertEqual(report["totals"], {"in": 30, "out": 4, "adjust": 0})

    def test_po_create_and_receive(self):
        self.run_ok("supplier", "add", "다원상회", "--lead-days", "5")
        self.run_ok("item", "add", "A-1", "녹차", "--cost", "4000")
        self.assertIn("발주서 1번", self.run_ok("po", "create", "1", "A-1:24"))
        self.run_ok("po", "receive", "1")
        self.assertEqual(json.loads(self.run_ok("stock", "show", "A-1", "--json"))[0]["stock"], 24)


if __name__ == "__main__":
    unittest.main()
