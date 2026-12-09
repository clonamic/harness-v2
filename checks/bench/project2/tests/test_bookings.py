from darak import bookings, clock, ledger
from darak.models import DONE

from tests.helpers import StoreCase


class CreateTest(StoreCase):
    def setUp(self):
        super().setUp()
        self.basics()

    def test_prepaid_pays_when_booking(self):
        booking = self.book()
        self.assertEqual((booking.price, booking.paid), (20000, 20000))
        self.assertEqual([(entry.kind, entry.amount) for entry in ledger.for_booking(self.store, booking.id)], [("charge", 20000)])

    def test_postpaid_pays_nothing_now(self):
        booking = self.book(member="corp")
        self.assertEqual((booking.price, booking.paid), (20000, 0))
        self.assertEqual(ledger.for_booking(self.store, booking.id), [])

    def test_overlap_is_refused(self):
        self.book(start="2026-12-03 10:00", end="12:00")
        with self.assertRaises(bookings.BookingError):
            self.book(start="2026-12-03 11:30", end="13:00")

    def test_other_room_does_not_overlap(self):
        self.book(start="2026-12-03 10:00", end="12:00")
        self.assertEqual(self.book(room="B", start="2026-12-03 10:00", end="12:00").room, "B")

    def test_past_is_refused(self):
        with self.assertRaises(bookings.BookingError):
            self.book(start="2026-11-30 10:00", end="11:00")

    def test_outside_hours_is_refused(self):
        with self.assertRaises(bookings.BookingError):
            self.book(start="2026-12-03 22:00", end="23:30")

    def test_end_before_start_is_refused(self):
        with self.assertRaises(bookings.BookingError):
            self.book(start="2026-12-03 10:00", end="09:00")


class ExtendTest(StoreCase):
    def setUp(self):
        super().setUp()
        self.basics()

    def test_prepaid_pays_the_difference(self):
        booking = self.book(start="2026-12-03 10:00", end="11:00")
        booking, extra = bookings.extend(self.store, booking.id, clock.parse("2026-12-03 12:00"))
        self.assertEqual((booking.price, booking.paid, extra), (40000, 40000, 20000))

    def test_cannot_run_into_the_next_booking(self):
        first = self.book(start="2026-12-03 10:00", end="11:00")
        self.book(start="2026-12-03 11:00", end="12:00")
        with self.assertRaises(bookings.BookingError):
            bookings.extend(self.store, first.id, clock.parse("2026-12-03 11:30"))


class CheckoutTest(StoreCase):
    def test_checkout_marks_done(self):
        self.basics()
        booking = self.book(member="corp")
        booking = bookings.checkout(self.store, booking.id, clock.parse("2026-12-03 10:50"))
        self.assertEqual((booking.status, booking.checkout), (DONE, "2026-12-03 10:50"))
