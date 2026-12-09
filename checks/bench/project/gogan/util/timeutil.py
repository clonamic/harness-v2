"""시간 다루기.

저장은 UTC 문자열로 하고, 업무 기준(하루, 한 달)은 한국 시간(KST)으로 본다.
범위는 늘 [시작, 끝)이다. 끝 시각은 범위에 들지 않는다.
"""
from datetime import date, datetime, time, timedelta, timezone

KST = timezone(timedelta(hours=9), "KST")
UTC = timezone.utc
STORAGE_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
LOCAL_FORMATS = ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M", "%Y-%m-%d")


def now():
    """지금 시각(UTC)."""
    return datetime.now(UTC)


def to_storage(moment):
    """저장용 UTC 문자열로 바꾼다. 시간대가 없는 값은 KST로 본다."""
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=KST)
    return moment.astimezone(UTC).strftime(STORAGE_FORMAT)


def from_storage(text):
    """저장된 문자열을 시각으로 읽는다."""
    return datetime.strptime(text, STORAGE_FORMAT).replace(tzinfo=UTC)


def parse_local(text):
    """사용자가 적은 시각을 KST로 읽는다. 날짜만 적으면 그날 0시다."""
    text = text.strip()
    for pattern in LOCAL_FORMATS:
        try:
            return datetime.strptime(text, pattern).replace(tzinfo=KST)
        except ValueError:
            continue
    raise ValueError(f"시각을 읽을 수 없다: {text!r}")


def parse_day(text):
    """ "2026-11-03" 같은 날짜를 읽는다."""
    try:
        return date.fromisoformat(text.strip())
    except ValueError:
        raise ValueError(f"날짜를 읽을 수 없다: {text!r}") from None


def parse_month(text):
    """ "2026-11"을 (2026, 11)로 읽는다."""
    try:
        year, month = text.strip().split("-")
        year, month = int(year), int(month)
    except ValueError:
        raise ValueError(f"달을 읽을 수 없다: {text!r}") from None
    if not 1 <= month <= 12:
        raise ValueError(f"달을 읽을 수 없다: {text!r}")
    return year, month


def business_day(moment):
    """그 시각이 속한 업무일(KST 날짜)."""
    return moment.astimezone(KST).date()


def today(moment=None):
    """오늘의 업무일."""
    return business_day(moment or now())


def _local_midnight(day):
    """그날 KST 자정을 UTC 시각으로 돌려준다."""
    return datetime.combine(day, time.min, tzinfo=UTC)


def day_bounds(day):
    """업무일 하루의 저장 시각 범위 (시작, 끝)."""
    return to_storage(_local_midnight(day)), to_storage(_local_midnight(day + timedelta(days=1)))


def month_bounds(year, month):
    """한 달의 저장 시각 범위 (시작, 끝)."""
    first = date(year, month, 1)
    following = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)
    return to_storage(_local_midnight(first)), to_storage(_local_midnight(following))


def week_bounds(day):
    """그날이 든 주(월요일 시작)의 저장 시각 범위."""
    monday = day - timedelta(days=day.weekday())
    return to_storage(_local_midnight(monday)), to_storage(_local_midnight(monday + timedelta(days=7)))


def shift_storage(text, *, hours=0, days=0):
    """저장 문자열을 그만큼 옮긴다."""
    return to_storage(from_storage(text) + timedelta(hours=hours, days=days))


def format_local(value, with_time=True):
    """저장 문자열이나 시각을 KST로 보여 준다."""
    moment = from_storage(value) if isinstance(value, str) else value
    return moment.astimezone(KST).strftime("%Y-%m-%d %H:%M" if with_time else "%Y-%m-%d")


def days_between(first, second):
    """두 날짜 사이의 날 수. second가 뒤면 양수다."""
    return (second - first).days


def last_days(count, until=None):
    """until(기본 오늘)까지 count일의 저장 시각 범위. until 당일을 포함한다."""
    until = until or today()
    start = until - timedelta(days=count - 1)
    return day_bounds(start)[0], day_bounds(until)[1]
