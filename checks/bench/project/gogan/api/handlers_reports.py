"""리포트 API."""
from gogan.domain.errors import ValidationError
from gogan.jobs import reorder_job
from gogan.services import alerts, reports
from gogan.util import timeutil


def monthly(conn, query, body):
    """GET /api/reports/monthly?month=YYYY-MM"""
    if not query.get("month"):
        raise ValidationError("month가 없다 (예: 2026-11)")
    year, month = timeutil.parse_month(query["month"])
    rows = reports.monthly_summary(conn, year, month)
    return 200, {"month": f"{year:04d}-{month:02d}", "rows": rows, "totals": reports.totals(rows)}


def low(conn, query, body):
    """GET /api/reports/low  재고가 부족한 품목."""
    rows = alerts.low_stock(conn)
    return 200, [
        {"sku": row["sku"], "name": row["name"], "stock": row["stock"], "reorder_point": row["reorder_point"], "shortage": row["shortage"]}
        for row in rows
    ]


def reorder(conn, query, body):
    """GET /api/reports/reorder  지금 발주가 필요한 품목의 제안. 발주서는 만들지 않는다."""
    return 200, [suggestion.as_dict() for suggestion in reorder_job.suggestions(conn)]


def expiring(conn, query, body):
    """GET /api/reports/expiring?days=14&today=YYYY-MM-DD"""
    days = int(query.get("days", 14))
    if days < 0:
        raise ValidationError("days는 0 이상이어야 한다")
    today = timeutil.parse_day(query["today"]) if query.get("today") else None
    return 200, alerts.expiring_lots(conn, today, days)
