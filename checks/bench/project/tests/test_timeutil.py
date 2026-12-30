import unittest
from datetime import date, datetime

from gogan.util import timeutil


class TimeutilTest(unittest.TestCase):
    def test_storage_round_trip(self):
        moment = datetime(2026, 11, 3, 14, 20, tzinfo=timeutil.KST)
        text = timeutil.to_storage(moment)
        self.assertEqual(text, "2026-11-03T05:20:00Z")
        self.assertEqual(timeutil.from_storage(text), moment)

    def test_naive_values_are_read_as_kst(self):
        self.assertEqual(timeutil.to_storage(datetime(2026, 11, 3, 14, 20)), "2026-11-03T05:20:00Z")

    def test_parse_local(self):
        self.assertEqual(timeutil.to_storage(timeutil.parse_local("2026-11-03 14:20")), "2026-11-03T05:20:00Z")
        self.assertEqual(timeutil.to_storage(timeutil.parse_local("2026-11-03T14:20:30")), "2026-11-03T05:20:30Z")
        with self.assertRaises(ValueError):
            timeutil.parse_local("어제")

    def test_parse_month(self):
        self.assertEqual(timeutil.parse_month("2026-11"), (2026, 11))
        for text in ("2026-13", "2026", "11월"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                timeutil.parse_month(text)

    def test_business_day(self):
        self.assertEqual(timeutil.business_day(timeutil.parse_local("2026-11-03 14:20")), date(2026, 11, 3))

    def test_day_bounds_cover_the_afternoon(self):
        start, end = timeutil.day_bounds(date(2026, 11, 3))
        afternoon = timeutil.to_storage(timeutil.parse_local("2026-11-03 14:20"))
        self.assertTrue(start <= afternoon < end)

    def test_month_bounds_are_ordered_and_cover_the_middle(self):
        start, end = timeutil.month_bounds(2026, 12)
        middle = timeutil.to_storage(timeutil.parse_local("2026-12-15 12:00"))
        self.assertTrue(start <= middle < end)
        self.assertTrue(end.startswith("2027-01-01"))

    def test_week_bounds_start_on_monday(self):
        start, end = timeutil.week_bounds(date(2026, 11, 5))  # 목요일
        self.assertTrue(start.startswith("2026-11-02"))
        self.assertTrue(end.startswith("2026-11-09"))

    def test_format_local(self):
        self.assertEqual(timeutil.format_local("2026-11-03T05:20:00Z"), "2026-11-03 14:20")
        self.assertEqual(timeutil.format_local("2026-11-03T05:20:00Z", with_time=False), "2026-11-03")


if __name__ == "__main__":
    unittest.main()
