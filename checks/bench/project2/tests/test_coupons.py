from darak import bookings, coupons

from tests.helpers import StoreCase


class CouponTest(StoreCase):
    def setUp(self):
        super().setUp()
        self.basics()

    def test_amount_coupon(self):
        self.coupon("GIFT", "amount", 3000)
        booking = self.book(coupon="gift")
        self.assertEqual((booking.price, booking.discount, booking.paid), (20000, 3000, 17000))

    def test_percent_coupon_drops_won_fractions(self):
        self.coupon("TEN", "percent", 10)
        booking = self.book(room="B", end="11:30", coupon="TEN")
        self.assertEqual((booking.price, booking.discount, booking.paid), (18000, 1800, 16200))

    def test_coupon_is_used_once(self):
        self.coupon()
        self.book(coupon="GIFT")
        with self.assertRaises(ValueError):
            self.book(start="2026-12-04 10:00", end="11:00", coupon="GIFT")

    def test_expired_coupon(self):
        self.coupon(expires="2026-12-02")
        with self.assertRaises(ValueError):
            self.book(coupon="GIFT")

    def test_postpaid_cannot_use_coupons(self):
        self.coupon()
        with self.assertRaises(bookings.BookingError):
            self.book(member="corp", coupon="GIFT")

    def test_discount_never_exceeds_price(self):
        coupon = coupons.add(self.store, "BIG", "amount", 50000)
        self.assertEqual(coupons.discount(coupon, 20000), 20000)
