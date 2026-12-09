import unittest

from darak import members

from tests.helpers import StoreCase


class PhoneTest(unittest.TestCase):
    def test_forms(self):
        for text in ("010-2345-6789", "01023456789", "+82 10 2345 6789", "010 2345 6789"):
            self.assertEqual(members.normalize_phone(text), "010-2345-6789")

    def test_old_ten_digit_numbers(self):
        self.assertEqual(members.normalize_phone("011-234-5678"), "011-234-5678")

    def test_not_a_phone(self):
        with self.assertRaises(ValueError):
            members.normalize_phone("02-123-4567")


class MembersTest(StoreCase):
    def test_find_by_any_form(self):
        self.basics()
        self.assertEqual(members.find_by_phone(self.store, "+82 10 2345 6789").id, "kim")

    def test_same_phone_twice(self):
        self.basics()
        with self.assertRaises(ValueError):
            members.add(self.store, "kim2", "김하늘", "01023456789")

    def test_ids_ignore_case(self):
        self.basics()
        self.assertEqual(members.get(self.store, "KIM").name, "김하늘")
