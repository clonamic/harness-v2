import unittest

from gogan.api import app
from gogan.services import receiving
from tests.helpers import add_item, memory_db


class ApiTest(unittest.TestCase):
    def setUp(self):
        self.conn = memory_db()
        add_item(self.conn, "A-1", "녹차", pack_size=12)
        receiving.receive(self.conn, "A-1", 30)

    def tearDown(self):
        self.conn.close()

    def call(self, method, path, query=None, body=None):
        return app.handle(self.conn, method, path, query, body)

    def test_health(self):
        self.assertEqual(self.call("GET", "/api/health"), (200, {"ok": True}))

    def test_list_and_get_item(self):
        status, items = self.call("GET", "/api/items")
        self.assertEqual((status, [(item["sku"], item["stock"]) for item in items]), (200, [("A-1", 30)]))
        status, item = self.call("GET", "/api/items/A-1")
        self.assertEqual((status, item["name"], item["stock"]), (200, "녹차", 30))

    def test_get_missing_item(self):
        self.assertEqual(self.call("GET", "/api/items/NOPE")[0], 404)

    def test_create_item(self):
        status, item = self.call("POST", "/api/items", body={"sku": "b-1", "name": " 커피 ", "pack_size": 6})
        self.assertEqual((status, item["sku"], item["name"], item["pack_size"]), (201, "B-1", "커피", 6))
        self.assertEqual(self.call("POST", "/api/items", body={"sku": "b-1", "name": "커피"})[0], 409)
        self.assertEqual(self.call("POST", "/api/items", body={"sku": "b 2", "name": "커피"})[0], 400)

    def test_ship_through_the_api(self):
        status, movement = self.call("POST", "/api/movements", body={"sku": "A-1", "kind": "out", "qty": "1BOX", "ref": "SO-9"})
        self.assertEqual((status, movement["qty"], movement["ref"]), (201, 12, "SO-9"))
        self.assertEqual(self.call("GET", "/api/stock/A-1")[1]["stock"], 18)
        self.assertEqual(self.call("POST", "/api/movements", body={"sku": "A-1", "kind": "out", "qty": 100})[0], 409)

    def test_unknown_path_and_method(self):
        self.assertEqual(self.call("GET", "/api/nothing")[0], 404)
        self.assertEqual(self.call("DELETE", "/api/items")[0], 405)

    def test_monthly_report_needs_a_month(self):
        self.assertEqual(self.call("GET", "/api/reports/monthly")[0], 400)


if __name__ == "__main__":
    unittest.main()
