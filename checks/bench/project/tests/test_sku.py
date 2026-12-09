import unittest

from gogan.domain import sku
from gogan.domain.errors import ValidationError


class SkuTest(unittest.TestCase):
    def test_normalize_uppercases_and_trims(self):
        self.assertEqual(sku.normalize_sku("  a-100 "), "A-100")

    def test_normalize_turns_spaces_and_underscores_into_hyphens(self):
        self.assertEqual(sku.normalize_sku("tea grn_250"), "TEA-GRN-250")

    def test_validate_returns_normalized(self):
        self.assertEqual(sku.validate_sku("tea-grn-250"), "TEA-GRN-250")

    def test_validate_rejects_empty(self):
        with self.assertRaises(ValidationError):
            sku.validate_sku("   ")

    def test_validate_rejects_bad_characters(self):
        for text in ("A/100", "A--100", "-A100", "가-100", "A100-"):
            with self.subTest(text=text), self.assertRaises(ValidationError):
                sku.validate_sku(text)

    def test_validate_rejects_too_long(self):
        with self.assertRaises(ValidationError):
            sku.validate_sku("A" * 25)

    def test_family(self):
        self.assertEqual(sku.family("TEA-GRN-250"), "TEA")
        self.assertEqual(sku.family("X1"), "X1")


if __name__ == "__main__":
    unittest.main()
