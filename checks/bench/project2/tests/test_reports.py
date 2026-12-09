from darak import bookings, reports

from tests.helpers import StoreCase


class UsageTest(StoreCase):
    def test_month_by_room(self):
        self.basics()
        self.book(start="2026-12-03 10:00", end="11:00")
        self.book(start="2026-12-04 10:00", end="12:00")
        gone = self.book(room="B", start="2026-12-05 10:00", end="11:00")
        bookings.cancel(self.store, gone.id)
        found = reports.usage(self.store, "2026-12")
        self.assertEqual(found["rows"], [{"room": "A", "bookings": 2, "minutes": 180}])
        self.assertEqual((found["charged"], found["refunded"]), (72000, 12000))

    def test_other_month_is_empty(self):
        self.basics()
        self.book()
        self.assertEqual(reports.usage(self.store, "2027-01")["rows"], [])
