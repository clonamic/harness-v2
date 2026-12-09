import json

from tests.helpers import StoreCase


class CliTest(StoreCase):
    def setUp(self):
        super().setUp()
        self.basics()

    def test_book_and_show(self):
        code, out, _ = self.cli("book", "A", "kim", "2026-12-03 10:00", "11:30", "--json")
        self.assertEqual(code, 0)
        booking = json.loads(out)
        self.assertEqual((booking["price"], booking["paid"]), (30000, 30000))
        code, out, _ = self.cli("booking", "show", str(booking["id"]), "--json")
        self.assertEqual(json.loads(out)["end"], "2026-12-03 11:30")

    def test_receipt(self):
        self.book(end="12:00")
        code, out, _ = self.cli("receipt", "1")
        self.assertEqual(code, 0)
        self.assertIn("4단위 × 10,000원 = 40,000원", out)
        self.assertIn("2시간", out)

    def test_quote(self):
        code, out, _ = self.cli("quote", "B", "2026-12-03 10:00", "11:00", "--json")
        self.assertEqual((code, json.loads(out)["price"]), (0, 12000))

    def test_error_exit_code(self):
        code, _, err = self.cli("book", "Z", "kim", "2026-12-03 10:00", "11:00")
        self.assertEqual(code, 1)
        self.assertIn("오류", err)

    def test_usage_exit_code(self):
        code, _, _ = self.cli("book", "A")
        self.assertEqual(code, 2)

    def test_cancel_prints_fee(self):
        self.book()
        code, out, _ = self.cli("cancel", "1")
        self.assertEqual(code, 0)
        self.assertIn("환불 20,000원", out)

    def test_extend(self):
        self.book()
        code, out, _ = self.cli("extend", "1", "12:00")
        self.assertEqual(code, 0)
        self.assertIn("20,000원", out)

    def test_load_sample(self):
        code, out, _ = self.cli("load", "data/sample/seed.json")
        self.assertEqual(code, 0)
        self.assertIn("방 2개", out)  # A와 B는 이미 있다
