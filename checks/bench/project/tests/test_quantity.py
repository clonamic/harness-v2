import unittest

from gogan.domain import quantity
from gogan.domain.errors import ValidationError


class QuantityTest(unittest.TestCase):
    def test_parse_plain_number(self):
        self.assertEqual(quantity.parse_quantity("12"), (12, "EA"))

    def test_parse_box(self):
        self.assertEqual(quantity.parse_quantity("3BOX"), (3, "BOX"))
        self.assertEqual(quantity.parse_quantity(" 3 box "), (3, "BOX"))

    def test_parse_negative_for_adjustments(self):
        self.assertEqual(quantity.parse_quantity("-4"), (-4, "EA"))

    def test_parse_rejects_garbage(self):
        for text in ("", "three", "1.5", "3 boxes of tea"):
            with self.subTest(text=text), self.assertRaises(ValidationError):
                quantity.parse_quantity(text)

    def test_parse_rejects_unknown_unit(self):
        with self.assertRaises(ValidationError):
            quantity.parse_quantity("3CRATE")

    def test_to_base(self):
        self.assertEqual(quantity.to_base(3, "BOX", 12), 36)
        self.assertEqual(quantity.to_base(5, "EA", 12), 5)

    def test_boxes_needed_rounds_up(self):
        self.assertEqual(quantity.boxes_needed(24, 12), 2)
        self.assertEqual(quantity.boxes_needed(25, 12), 3)
        self.assertEqual(quantity.boxes_needed(1, 12), 1)

    def test_round_up_to_pack(self):
        self.assertEqual(quantity.round_up_to_pack(25, 12), 36)
        self.assertEqual(quantity.round_up_to_pack(7, 1), 7)

    def test_describe(self):
        self.assertEqual(quantity.describe(36, "EA", 12), "36 EA (3박스)")
        self.assertEqual(quantity.describe(40, "EA", 12), "40 EA (3박스 + 4)")
        self.assertEqual(quantity.describe(5, "EA", 12), "5 EA")


if __name__ == "__main__":
    unittest.main()
