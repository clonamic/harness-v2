from darak import bookings, ledger

from tests.helpers import StoreCase


class CancelTest(StoreCase):
    def setUp(self):
        super().setUp()
        self.basics()

    def refunds(self, booking):
        return [entry.amount for entry in ledger.for_booking(self.store, booking.id) if entry.kind == "refund"]

    def test_free_more_than_a_day_before(self):
        booking = self.book(start="2026-12-03 10:00")
        result = bookings.cancel(self.store, booking.id)
        self.assertEqual((result["fee"], result["refund"]), (0, 20000))
        self.assertEqual(self.refunds(booking), [20000])

    def test_half_within_a_day(self):
        booking = self.book(start="2026-12-03 10:00")
        self.at("2026-12-02 15:00")
        result = bookings.cancel(self.store, booking.id)
        self.assertEqual((result["rate"], result["fee"], result["refund"]), (50, 10000, 10000))

    def test_after_start_keeps_everything(self):
        booking = self.book(start="2026-12-03 10:00")
        self.at("2026-12-03 10:30")
        result = bookings.cancel(self.store, booking.id)
        self.assertEqual((result["fee"], result["refund"]), (20000, 0))
        self.assertEqual(self.refunds(booking), [])

    def test_free_cancel_returns_the_coupon(self):
        self.coupon()
        booking = self.book(coupon="GIFT")
        bookings.cancel(self.store, booking.id)
        self.assertIsNone(self.store.get("coupons", "GIFT").used_by)

    def test_cannot_cancel_twice(self):
        booking = self.book()
        bookings.cancel(self.store, booking.id)
        with self.assertRaises(bookings.BookingError):
            bookings.cancel(self.store, booking.id)
        self.assertEqual(self.refunds(booking), [20000])

    def test_cancelled_slot_can_be_booked_again(self):
        booking = self.book()
        bookings.cancel(self.store, booking.id)
        self.assertNotEqual(self.book().id, booking.id)
