"""월말 정산. 후불 회원이 그달에 실제로 쓴 시간을 청구서로 묶는다.

후불 회원의 예약은 만들 때 돈을 받지 않는다. 체크아웃한 시각까지 쓴 시간으로 값을 매긴다.
체크아웃은 카운터에서 하거나(`checkout`) 출입 기록을 가져와서 한다(doorlog.py).
체크아웃하지 않은 예약은 예약한 끝 시각까지 쓴 것으로 본다. 취소한 예약은 넣지 않는다.
같은 달을 다시 돌리면 그 회원의 그달 청구서를 새로 만들어 바꿔 끼운다.
"""
from darak import clock, pricing, rooms
from darak.models import CANCELLED, POSTPAID, Invoice


def used_minutes(booking):
    end = booking.checkout or booking.end
    return clock.minutes_between(clock.parse(booking.start), clock.parse(end))


def bill_line(room, booking):
    minutes = used_minutes(booking)
    amount = pricing.price(room, minutes)
    return {"booking": booking.id, "room": room.id, "minutes": minutes, "amount": amount}


def run(store, month):
    """그달의 청구서들을 만들어 돌려준다."""
    first, following = clock.month_range(month)
    postpaid = sorted(member.id for member in store.all("members") if member.plan == POSTPAID)
    made = []
    for member_id in postpaid:
        used = [
            booking
            for booking in sorted(store.all("bookings"), key=lambda booking: booking.start)
            if booking.member == member_id and booking.status != CANCELLED and first <= clock.parse(booking.start) < following
        ]
        if not used:
            continue
        lines = [bill_line(rooms.get(store, booking.room), booking) for booking in used]
        old = next((invoice for invoice in store.all("invoices") if (invoice.member, invoice.month) == (member_id, month)), None)
        invoice = Invoice(id=old.id if old else store.next_id("invoices"), member=member_id, month=month, lines=lines, total=sum(line["amount"] for line in lines))
        made.append(store.put("invoices", invoice))
    return made
