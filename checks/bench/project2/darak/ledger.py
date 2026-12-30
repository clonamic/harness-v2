"""장부. 돈이 오간 것을 한 줄씩 적는다. 후불 청구서는 장부가 아니라 청구서에 남는다."""
from darak import clock
from darak.models import Entry


def record(store, booking_id, kind, amount, note=""):
    if amount <= 0:
        raise ValueError("장부에는 0보다 큰 금액만 적는다")
    entry = Entry(id=store.next_id("ledger"), booking=booking_id, kind=kind, amount=amount, at=clock.fmt(clock.now()), note=note)
    return store.put("ledger", entry)


def for_booking(store, booking_id):
    return [entry for entry in store.all("ledger") if entry.booking == booking_id]


def in_month(store, month):
    """그달에 적은 줄들. 적은 시각(at)으로 가른다."""
    first, following = clock.month_range(month)
    return [entry for entry in store.all("ledger") if first <= clock.parse(entry.at) < following]
