"""요금 계산. 예약, 견적, 연장, 영수증, 월말 정산이 모두 여기를 부른다.

요금은 30분을 한 단위로 센다. 방의 시간당 요금을 반으로 나눈 것이 한 단위의 값이다.
"""
from darak import clock

SLOT_MINUTES = 30


def billable_slots(minutes):
    """쓴 시간(분)을 청구 단위의 수로 바꾼다. 시작한 단위는 다 받는다."""
    if minutes <= 0:
        return 0
    return max(1, minutes // SLOT_MINUTES)


def slot_rate(room):
    """한 단위(30분)의 값."""
    return room.hourly * SLOT_MINUTES // 60


def price(room, minutes):
    """정가. 쿠폰 할인은 넣지 않는다."""
    return billable_slots(minutes) * slot_rate(room)


def quote(room, start, end):
    """견적. 예약을 만들지 않고 값만 본다."""
    minutes = clock.minutes_between(start, end)
    return {"room": room.id, "minutes": minutes, "slots": billable_slots(minutes), "price": price(room, minutes)}
