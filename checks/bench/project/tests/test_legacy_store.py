import unittest

from gogan.services import receiving, shipping
from gogan.storage import legacy_store
from gogan.storage.items_repo import ItemsRepo
from tests.helpers import add_item, add_supplier, memory_db


class LegacyStoreTest(unittest.TestCase):
    def setUp(self):
        self.conn = memory_db()

    def tearDown(self):
        self.conn.close()

    def test_save_inserts_then_updates(self):
        self.assertTrue(legacy_store.save_item(self.conn, {"sku": "a-1", "name": "녹차", "pack_size": 12}))
        self.assertFalse(legacy_store.save_item(self.conn, {"sku": "A-1", "name": "유기농 녹차"}))
        item = legacy_store.fetch_item(self.conn, "A-1")
        self.assertEqual((item["name"], item["pack_size"], item["unit"]), ("유기농 녹차", 12, "EA"))

    def test_fetch_item_missing(self):
        self.assertIsNone(legacy_store.fetch_item(self.conn, "NOPE"))

    def test_fetch_items(self):
        add_item(self.conn, "B-1", "커피")
        add_item(self.conn, "A-1", "녹차")
        self.assertEqual([row["sku"] for row in legacy_store.fetch_items(self.conn)], ["A-1", "B-1"])

    def test_stock_of(self):
        add_item(self.conn, "A-1")
        receiving.receive(self.conn, "A-1", 10)
        shipping.ship(self.conn, "A-1", 4)
        self.assertEqual(legacy_store.stock_of(self.conn, "A-1"), 6)

    def test_stock_table(self):
        add_item(self.conn, "A-1")
        add_item(self.conn, "B-1")
        receiving.receive(self.conn, "A-1", 10)
        self.assertEqual(legacy_store.stock_table(self.conn)["A-1"], 10)

    def test_supplier_name(self):
        supplier = add_supplier(self.conn, "다원상회")
        self.assertEqual(legacy_store.supplier_name(self.conn, supplier.id), "다원상회")
        self.assertEqual(legacy_store.supplier_name(self.conn, None), "")

    def test_archived_flag_is_read(self):
        add_item(self.conn, "A-1")
        ItemsRepo(self.conn).set_archived("A-1")
        self.assertTrue(legacy_store.fetch_item(self.conn, "A-1")["archived"])


if __name__ == "__main__":
    unittest.main()
