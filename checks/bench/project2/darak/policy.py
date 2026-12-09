"""취소 규칙. 수수료율은 예약 시작까지 남은 시간으로 정한다.

- 24시간 넘게 남았으면 수수료가 없다.
- 24시간 이하로 남았으면 낸 금액의 50%.
- 시작한 뒤에 취소하면 100%. 시작한 뒤의 취소도 받는다(노쇼 처리).
"""
from darak import clock

FREE_HOURS = 24
LATE_RATE = 50
NOSHOW_RATE = 100


def fee_rate(booking, now):
    """취소 수수료율(%)."""
    left = clock.hours_until(clock.parse(booking.start), now)
    if left <= 0:
        return NOSHOW_RATE
    if left > FREE_HOURS:
        return 0
    return LATE_RATE
