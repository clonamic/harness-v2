import unittest

from darak import clock, pricing
from darak.models import Room

ROOM = Room(id="A", name="회의실 A", hourly=20000)


class SlotsTest(unittest.TestCase):
    def test_nothing_for_zero(self):
        self.assertEqual(pricing.billable_slots(0), 0)

    def test_short_use_is_one_slot(self):
        self.assertEqual(pricing.billable_slots(20), 1)

    def test_whole_hours(self):
        self.assertEqual(pricing.billable_slots(60), 2)
        self.assertEqual(pricing.billable_slots(120), 4)

    def test_hour_and_a_half(self):
        self.assertEqual(pricing.billable_slots(90), 3)


class PriceTest(unittest.TestCase):
    def test_slot_rate_is_half_the_hourly(self):
        self.assertEqual(pricing.slot_rate(ROOM), 10000)

    def test_price_of_an_hour(self):
        self.assertEqual(pricing.price(ROOM, 60), 20000)

    def test_quote(self):
        start = clock.parse("2026-12-03 10:00")
        found = pricing.quote(ROOM, start, clock.parse("2026-12-03 11:30"))
        self.assertEqual(found, {"room": "A", "minutes": 90, "slots": 3, "price": 30000})
