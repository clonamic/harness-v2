"""리포트. 방마다 한 달 이용."""
from darak import clock, ledger
from darak.models import CANCELLED


def usage(store, month):
    """그달에 시작한 예약을 방마다 모은다. 돈은 그달 장부와 그달 청구서에서 읽는다."""
    first, following = clock.month_range(month)
    rows = {}
    for booking in store.all("bookings"):
        if booking.status == CANCELLED or not first <= clock.parse(booking.start) < following:
            continue
        row = rows.setdefault(booking.room, {"room": booking.room, "bookings": 0, "minutes": 0})
        row["bookings"] += 1
        row["minutes"] += clock.minutes_between(clock.parse(booking.start), clock.parse(booking.checkout or booking.end))
    entries = ledger.in_month(store, month)
    return {
        "month": month,
        "rows": [rows[key] for key in sorted(rows)],
        "charged": sum(entry.amount for entry in entries if entry.kind == "charge"),
        "refunded": sum(entry.amount for entry in entries if entry.kind == "refund"),
        "invoiced": sum(invoice.total for invoice in store.all("invoices") if invoice.month == month),
    }
