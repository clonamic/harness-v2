"""영수증 글."""
from darak import clock, pricing
from darak.models import CANCELLED, POSTPAID

STATUS = {"booked": "예약됨", "cancelled": "취소됨", "done": "이용 마침"}


def won(amount):
    return f"{amount:,}원"


def duration(minutes):
    hours, rest = divmod(minutes, 60)
    return " ".join(part for part in (f"{hours}시간" if hours else "", f"{rest}분" if rest else "") if part) or "0분"


def render(booking, room, member):
    minutes = clock.minutes_between(clock.parse(booking.start), clock.parse(booking.end))
    lines = [
        f"다락 영수증 #{booking.id}",
        f"방    {room.name} ({room.id})",
        f"회원  {member.name}",
        f"이용  {booking.start} ~ {booking.end[-5:]} ({duration(minutes)})",
        f"요금  {pricing.billable_slots(minutes)}단위 × {won(pricing.slot_rate(room))} = {won(booking.price)}",
    ]
    if booking.discount:
        lines.append(f"할인  -{won(booking.discount)} ({booking.coupon})")
    lines.append("결제  후불 (월말 정산)" if member.plan == POSTPAID else f"결제  {won(booking.paid)}")
    lines.append(f"상태  {STATUS.get(booking.status, booking.status)}")
    if booking.status == CANCELLED:
        lines.append("취소한 예약이다. 환불은 장부(ledger list)에서 본다.")
    return "\n".join(lines)
