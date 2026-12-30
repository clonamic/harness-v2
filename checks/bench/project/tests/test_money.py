import unittest

from gogan.domain import money


class MoneyTest(unittest.TestCase):
    def test_format_and_parse(self):
        self.assertEqual(money.format_won(1234567), "1,234,567원")
        self.assertEqual(money.parse_won("1,234,567원"), 1234567)

    def test_parse_rejects_text(self):
        with self.assertRaises(ValueError):
            money.parse_won("만원")

    def test_round_half_up(self):
        self.assertEqual(money.round_half_up(5, 2), 3)
        self.assertEqual(money.round_half_up(7, 2), 4)
        self.assertEqual(money.round_half_up(10, 4), 3)
        self.assertEqual(money.round_half_up(-5, 2), -3)

    def test_vat(self):
        self.assertEqual(money.vat_of(10000), 1000)
        self.assertEqual(money.vat_of(4205), 421)
        self.assertEqual(money.with_vat(10000), 11000)

    def test_supply_from_total(self):
        self.assertEqual(money.supply_from_total(11000), 10000)

    def test_average_cost(self):
        self.assertEqual(money.average_cost(1000, 3), 333)
        self.assertEqual(money.average_cost(1000, 0), 0)


if __name__ == "__main__":
    unittest.main()
