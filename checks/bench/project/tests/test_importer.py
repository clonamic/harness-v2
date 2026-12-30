import tempfile
import unittest
from pathlib import Path

from gogan.services import importer
from gogan.storage.items_repo import ItemsRepo
from gogan.storage.movements_repo import MovementsRepo
from gogan.storage.suppliers_repo import SuppliersRepo
from tests.helpers import memory_db

ITEMS = """sku,name,unit,pack_size,reorder_point,supplier
a-1,녹차,EA,12,24,다원상회
B-1,커피,EA,6,,콩볶는집
bad sku!,이상한 것,EA,1,0,
C-1,,EA,1,0,
D-1,상자,EA,많이,0,
"""

MOVEMENTS = """at,sku,kind,qty,ref,note
2026-11-02 10:00,A-1,in,2BOX,PO-1,
2026-11-03 14:00,a-1,out,5,SO-1,
2026-11-03 15:00,A-1,out,100,SO-2,너무 많다
2026-11-04 09:00,NOPE,in,5,,
2026-11-04 10:00,A-1,move,5,,
2026-11-05 11:00,A-1,adjust,-1,파손,
"""


class ImporterTest(unittest.TestCase):
    def setUp(self):
        self.conn = memory_db()
        self.folder = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.conn.close()
        self.folder.cleanup()

    def write(self, name, text, encoding="utf-8"):
        path = Path(self.folder.name) / name
        path.write_bytes(text.encode(encoding))
        return path

    def test_import_items(self):
        result = importer.import_items(self.conn, self.write("items.csv", ITEMS))
        self.assertEqual((result.created, result.updated, result.skipped), (2, 0, 3))
        self.assertEqual([line for line, _ in result.errors], [4, 5, 6])
        item = ItemsRepo(self.conn).get("A-1")
        self.assertEqual((item.name, item.pack_size, item.reorder_point), ("녹차", 12, 24))
        self.assertEqual(SuppliersRepo(self.conn).get(item.supplier_id).name, "다원상회")

    def test_import_items_reads_excel_files(self):
        result = importer.import_items(self.conn, self.write("items.csv", ITEMS, "cp949"))
        self.assertEqual(result.created, 2)
        self.assertEqual(ItemsRepo(self.conn).get("B-1").name, "커피")

    def test_import_movements(self):
        importer.import_items(self.conn, self.write("items.csv", ITEMS))
        result = importer.import_movements(self.conn, self.write("movements.csv", MOVEMENTS))
        self.assertEqual((result.created, result.skipped), (3, 3))
        self.assertEqual([line for line, _ in result.errors], [4, 5, 6])
        self.assertEqual(MovementsRepo(self.conn).stock_of("A-1"), 24 - 5 - 1)

    def test_missing_columns(self):
        with self.assertRaises(ValueError):
            importer.import_items(self.conn, self.write("items.csv", "sku\nA-1\n"))

    def test_import_orders_ships_whole_orders(self):
        importer.import_items(self.conn, self.write("items.csv", ITEMS))
        importer.import_movements(self.conn, self.write("movements.csv", "at,sku,kind,qty\n2026-11-02 10:00,A-1,in,10\n2026-11-02 10:00,B-1,in,4\n"))
        orders = "order_no,sku,qty\nSO-1,A-1,3\nSO-1,B-1,1\nSO-2,A-1,2\nSO-2,B-1,9\n"
        result = importer.import_orders(self.conn, self.write("orders.csv", orders))
        self.assertEqual((result.created, result.skipped), (2, 2))
        stock = MovementsRepo(self.conn).stock_all()
        self.assertEqual((stock["A-1"], stock["B-1"]), (7, 3))

    def test_import_orders_keeps_the_order_number(self):
        importer.import_items(self.conn, self.write("items.csv", ITEMS))
        importer.import_movements(self.conn, self.write("movements.csv", "at,sku,kind,qty\n2026-11-02 10:00,A-1,in,10\n"))
        importer.import_orders(self.conn, self.write("orders.csv", "order_no,sku,qty\nSO-7,A-1,1\n"))
        self.assertEqual(MovementsRepo(self.conn).list_for_sku("A-1")[-1].ref, "SO-7")


if __name__ == "__main__":
    unittest.main()
