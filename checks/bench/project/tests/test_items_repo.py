import unittest

from gogan.domain.errors import Duplicate, NotFound
from gogan.domain.models import Item
from gogan.storage.items_repo import ItemsRepo
from tests.helpers import add_item, memory_db


class ItemsRepoTest(unittest.TestCase):
    def setUp(self):
        self.conn = memory_db()
        self.repo = ItemsRepo(self.conn)

    def tearDown(self):
        self.conn.close()

    def test_add_and_get(self):
        self.repo.add(Item(sku="A-1", name="녹차", pack_size=12, reorder_point=24))
        item = self.repo.get("A-1")
        self.assertEqual((item.name, item.pack_size, item.reorder_point, item.archived), ("녹차", 12, 24, False))
        self.assertTrue(item.created_at)

    def test_add_rejects_duplicates(self):
        add_item(self.conn, "A-1")
        with self.assertRaises(Duplicate):
            add_item(self.conn, "A-1")

    def test_get_missing_raises(self):
        with self.assertRaises(NotFound):
            self.repo.get("NOPE")
        self.assertIsNone(self.repo.find("NOPE"))

    def test_update_changes_only_given_fields(self):
        add_item(self.conn, "A-1", "녹차", reorder_point=10)
        item = self.repo.update("A-1", name="유기농 녹차")
        self.assertEqual((item.name, item.reorder_point), ("유기농 녹차", 10))

    def test_update_rejects_unknown_fields(self):
        add_item(self.conn, "A-1")
        with self.assertRaises(ValueError):
            self.repo.update("A-1", created_at="2026-01-01T00:00:00Z")

    def test_archived_filter(self):
        add_item(self.conn, "A-1")
        add_item(self.conn, "A-2")
        self.repo.set_archived("A-2")
        self.assertEqual([item.sku for item in self.repo.list(archived=False)], ["A-1"])
        self.assertEqual([item.sku for item in self.repo.list(archived=True)], ["A-2"])
        self.assertEqual(len(self.repo.list()), 2)
        self.assertEqual(self.repo.count(archived=False), 1)

    def test_search_skips_archived(self):
        add_item(self.conn, "A-1", "녹차")
        add_item(self.conn, "A-2", "녹차 선물 세트")
        self.repo.set_archived("A-2")
        self.assertEqual([item.sku for item in self.repo.search("녹차")], ["A-1"])


if __name__ == "__main__":
    unittest.main()
