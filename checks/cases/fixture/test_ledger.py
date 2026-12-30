"""python -m unittest"""
import unittest

import ledger

ENTRIES = [
    ledger.make_entry("2026-11-01", "식비", 12000, "점심"),
    ledger.make_entry("2026-11-02", "교통", 1450),
    ledger.make_entry("2026-11-02", "식비", 8000),
]


class LedgerTest(unittest.TestCase):
    def test_total(self):
        self.assertEqual(ledger.total(ENTRIES), 21450)

    def test_by_category(self):
        self.assertEqual(ledger.by_category(ENTRIES), {"식비": 20000, "교통": 1450})

    def test_make_entry_rejects_bad_date(self):
        with self.assertRaises(ValueError):
            ledger.make_entry("11/01/2026", "식비", 1000)


if __name__ == "__main__":
    unittest.main()
