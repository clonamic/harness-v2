"""예약. 만들기, 연장, 체크아웃, 취소.

선불 회원은 예약할 때 낸다(쿠폰을 쓸 수 있다). 후불 회원은 예약할 때 내지 않고 월말 정산(settle.py) 때 청구한다.
"""
from darak import clock, coupons, ledger, members, policy, pricing, rooms, settings
from darak.models import BOOKED, CANCELLED, DONE, POSTPAID, PREPAID, Booking


class BookingError(ValueError):
    pass


def _check_hours(start, end):
    opens, closes = settings.opening_hours()
    if start.date() != end.date():
        raise BookingError("예약은 하루 안에서만 받는다")
    if f"{start:%H:%M}" < opens or f"{end:%H:%M}" > closes:
        raise BookingError(f"운영 시간({opens}~{closes}) 안에서만 예약한다")


def _overlapping(store, room_id, start, end, ignore=None):
    for booking in store.all("bookings"):
        if booking.room != room_id or booking.id == ignore or booking.status == CANCELLED:
            continue
        if clock.parse(booking.start) < end and start < clock.parse(booking.end):
            return booking
    return None


def get(store, booking_id):
    return store.get("bookings", booking_id)


def listing(store, day=None, member_id=None):
    found = [booking for booking in store.all("bookings") if (day is None or booking.start.startswith(day)) and (member_id is None or booking.member == member_id)]
    return sorted(found, key=lambda booking: (booking.start, booking.room))


def create(store, room_id, member_id, start, end, coupon_code=None):
    room = rooms.get(store, room_id)
    member = members.get(store, member_id)
    if not room.active:
        raise BookingError(f"예약을 받지 않는 방이다: {room.id}")
    if end <= start:
        raise BookingError("끝 시각이 시작 시각보다 늦어야 한다")
    _check_hours(start, end)
    current = clock.now()
    if start < current:
        raise BookingError("지난 시각에는 예약할 수 없다")
    if clash := _overlapping(store, room.id, start, end):
        raise BookingError(f"{clash.id}번 예약({clash.start}~{clash.end[-5:]})과 겹친다")
    booking = Booking(
        id=store.next_id("bookings"),
        room=room.id,
        member=member.id,
        start=clock.fmt(start),
        end=clock.fmt(end),
        price=pricing.price(room, clock.minutes_between(start, end)),
        created=clock.fmt(current),
    )
    if coupon_code:
        if member.plan == POSTPAID:
            raise BookingError("후불 회원은 쿠폰을 쓰지 않는다")
        coupon = coupons.check(store, coupon_code, start.date())
        booking.coupon, booking.discount = coupon.code, coupons.discount(coupon, booking.price)
        coupons.use(store, coupon.code, booking.id)
    if member.plan == PREPAID:
        booking.paid = booking.price - booking.discount
        if booking.paid:
            ledger.record(store, booking.id, "charge", booking.paid)
    return store.put("bookings", booking)


def extend(store, booking_id, new_end):
    """끝 시각을 늦춘다. 선불 회원은 늘어난 값을 더 낸다. (예약, 더 낸 금액)을 돌려준다."""
    booking = get(store, booking_id)
    if booking.status != BOOKED:
        raise BookingError(f"{booking.id}번 예약은 연장할 수 없다 (상태: {booking.status})")
    start, end = clock.parse(booking.start), clock.parse(booking.end)
    if new_end <= end:
        raise BookingError("연장한 끝 시각이 지금 끝 시각보다 늦어야 한다")
    _check_hours(start, new_end)
    if clash := _overlapping(store, booking.room, end, new_end, ignore=booking.id):
        raise BookingError(f"{clash.id}번 예약과 겹쳐서 연장할 수 없다")
    room = rooms.get(store, booking.room)
    new_price = pricing.price(room, clock.minutes_between(start, new_end))
    extra = new_price - booking.price
    booking.end, booking.price = clock.fmt(new_end), new_price
    if members.get(store, booking.member).plan == PREPAID and extra > 0:
        booking.paid += extra
        ledger.record(store, booking.id, "charge", extra, note="연장")
    store.put("bookings", booking)
    return booking, extra


def checkout(store, booking_id, at=None):
    """나간 시각을 적고 이용을 마친다. 후불 회원은 이 시각까지 쓴 시간으로 정산한다."""
    booking = get(store, booking_id)
    if booking.status != BOOKED:
        raise BookingError(f"{booking.id}번 예약은 체크아웃할 수 없다 (상태: {booking.status})")
    at = at or clock.now()
    if at <= clock.parse(booking.start):
        raise BookingError("체크아웃 시각이 시작 시각보다 늦어야 한다")
    booking.checkout, booking.status = clock.fmt(at), DONE
    return store.put("bookings", booking)


def cancel(store, booking_id):
    """예약을 취소하고, 낸 금액에서 수수료를 뺀 나머지를 돌려준다. 수수료 없이 취소하면 쿠폰도 돌려준다."""
    booking = get(store, booking_id)
    if booking.status != BOOKED:
        raise BookingError(f"{booking.id}번 예약은 취소할 수 없다 (상태: {booking.status})")
    rate = policy.fee_rate(booking, clock.now())
    fee = booking.paid * rate // 100
    refund = booking.paid - fee
    booking.status = CANCELLED
    if booking.coupon and rate == 0:
        coupons.release(store, booking.coupon)
    if refund:
        ledger.record(store, booking.id, "refund", refund, note=f"취소 수수료 {fee}원")
    store.put("bookings", booking)
    return {"booking": booking.id, "rate": rate, "fee": fee, "refund": refund}
