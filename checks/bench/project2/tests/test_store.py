import json

from darak import rooms
from darak.store import NotFound, Store, opened

from tests.helpers import StoreCase


class StoreTest(StoreCase):
    def test_round_trip(self):
        self.basics()
        self.store.save()
        again = Store(self.path)
        self.assertEqual([room.id for room in again.all("rooms")], ["A", "B"])

    def test_missing(self):
        with self.assertRaises(NotFound):
            self.store.get("rooms", "Z")

    def test_failed_change_is_not_saved(self):
        with self.assertRaises(ValueError):
            with opened(self.path) as store:
                rooms.add(store, "A", "회의실 A", 20000)
                rooms.add(store, "B", "이상한 방", 15001)
        self.assertEqual(Store(self.path).all("rooms"), [])

    def test_version_one_file(self):
        old = {"rooms": [{"id": "A", "name": "회의실 A", "hourly": 20000}], "members": [], "bookings": [{"id": 1, "room": "A", "member": "kim", "start": "2026-11-03 10:00", "end": "2026-11-03 11:00", "price": 20000, "paid": 20000}], "ledger": []}
        self.path.write_text(json.dumps(old), encoding="utf-8")
        store = Store(self.path)
        booking = store.get("bookings", 1)
        self.assertEqual((booking.discount, booking.coupon), (0, None))
        self.assertEqual(store.all("coupons"), [])
