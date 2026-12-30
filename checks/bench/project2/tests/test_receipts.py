from darak import bookings, receipts
from darak.models import Member, Room

from tests.helpers import StoreCase


class DurationTest(StoreCase):
    def test_words(self):
        self.assertEqual([receipts.duration(minutes) for minutes in (0, 30, 60, 90)], ["0분", "30분", "1시간", "1시간 30분"])


class RenderTest(StoreCase):
    def test_prepaid_with_coupon(self):
        self.basics()
        self.coupon()
        booking = self.book(coupon="GIFT")
        text = receipts.render(booking, Room(id="A", name="회의실 A", hourly=20000), Member(id="kim", name="김하늘"))
        self.assertIn("2단위 × 10,000원 = 20,000원", text)
        self.assertIn("할인  -3,000원 (GIFT)", text)
        self.assertIn("결제  17,000원", text)

    def test_postpaid(self):
        self.basics()
        booking = self.book(member="corp")
        text = receipts.render(booking, Room(id="A", name="회의실 A", hourly=20000), Member(id="corp", name="한빛", plan="postpaid"))
        self.assertIn("후불", text)

    def test_cancelled(self):
        self.basics()
        booking = self.book()
        bookings.cancel(self.store, booking.id)
        text = receipts.render(self.store.get("bookings", booking.id), Room(id="A", name="회의실 A", hourly=20000), Member(id="kim", name="김하늘"))
        self.assertIn("취소됨", text)
