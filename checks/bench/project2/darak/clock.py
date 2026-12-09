"""시각 다루기.

다락은 한 지점에서만 쓰므로 시각은 모두 그 지점의 벽시계 시각이다. 시간대를 붙이지 않는다.
시각은 "YYYY-MM-DD HH:MM" 글로 저장한다. 환경 변수 DARAK_NOW가 있으면 지금 시각 대신 그 값을 쓴다.
지난 날짜를 기준으로 다시 돌려 볼 때 쓴다.
"""
import os
from datetime import datetime, timedelta

FORMAT = "%Y-%m-%d %H:%M"


def now():
    fixed = os.environ.get("DARAK_NOW")
    if fixed:
        return parse(fixed)
    return datetime.now().replace(second=0, microsecond=0)


def parse(text):
    try:
        return datetime.strptime(text.strip(), FORMAT)
    except ValueError:
        raise ValueError(f"시각은 YYYY-MM-DD HH:MM 꼴로 적는다: {text!r}") from None


def fmt(moment):
    return moment.strftime(FORMAT)


def resolve_end(start, text):
    """끝 시각. "HH:MM"만 적으면 시작한 날의 그 시각이다."""
    text = text.strip()
    if len(text) <= 5:
        return parse(f"{start:%Y-%m-%d} {text}")
    return parse(text)


def minutes_between(start, end):
    return int((end - start).total_seconds() // 60)


def hours_until(moment, current):
    """current에서 moment까지 남은 시간(시간 단위, 소수). 지났으면 음수다."""
    return (moment - current).total_seconds() / 3600


def month_range(month):
    """"YYYY-MM"의 첫날 0시와 다음 달 첫날 0시."""
    try:
        first = datetime.strptime(month + "-01", "%Y-%m-%d")
    except ValueError:
        raise ValueError(f"달은 YYYY-MM 꼴로 적는다: {month!r}") from None
    following = (first.replace(day=28) + timedelta(days=4)).replace(day=1)
    return first, following
