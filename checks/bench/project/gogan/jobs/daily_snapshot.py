"""일일 재고 스냅샷. 하루의 마감 재고를 품목별로 적어 둔다. 새벽에 어제 것을 적는다."""
from datetime import datetime, timedelta, timezone

from gogan.storage.db import transaction
from gogan.storage.movements_repo import MovementsRepo
from gogan.storage.snapshots_repo import SnapshotsRepo
from gogan.util import timeutil


def closing_cutoff(day):
    """그날 영업이 끝나는 시각(다음 날 0시)의 저장 문자열."""
    following = day + timedelta(days=1)
    return datetime(following.year, following.month, following.day, tzinfo=timezone.utc).strftime(timeutil.STORAGE_FORMAT)


def run(conn, day=None, now=None):
    """day의 마감 재고를 적는다. day가 없으면 어제다. 같은 날을 다시 돌려도 결과가 같다. (날짜, 품목 수)를 돌려준다."""
    if day is None:
        day = timeutil.today(now) - timedelta(days=1)
    stock = MovementsRepo(conn).stock_before(closing_cutoff(day))
    with transaction(conn):
        count = SnapshotsRepo(conn).replace_day(day.isoformat(), stock)
    return day, count


def backfill(conn, first, last):
    """first부터 last까지 날마다 스냅샷을 적는다. 적은 날 수를 돌려준다."""
    day, days = first, 0
    while day <= last:
        run(conn, day)
        day += timedelta(days=1)
        days += 1
    return days
