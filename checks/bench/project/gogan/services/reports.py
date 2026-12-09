"""리포트. 입출고 기록을 기간별로 모은다."""
from gogan.domain import money
from gogan.storage import legacy_store
from gogan.storage.items_repo import ItemsRepo
from gogan.storage.movements_repo import MovementsRepo
from gogan.util import timeutil

EMPTY = {"in": 0, "out": 0, "adjust": 0}


def _period_rows(conn, start, end):
    """기간의 품목별 기초, 입고, 출고, 조정, 기말. 기초 재고도 움직임도 없는 품목은 빠진다."""
    movements = MovementsRepo(conn)
    opening = movements.stock_before(start)
    totals = movements.totals_between(start, end)
    names = {item.sku: item.name for item in ItemsRepo(conn).list()}
    rows = []
    for sku in sorted(set(opening) | set(totals)):
        moved = totals.get(sku, EMPTY)
        begin = opening.get(sku, 0)
        rows.append(
            {
                "sku": sku,
                "name": names.get(sku, ""),
                "opening": begin,
                "in": moved["in"],
                "out": moved["out"],
                "adjust": moved["adjust"],
                "closing": begin + moved["in"] - moved["out"] + moved["adjust"],
            }
        )
    return rows


def monthly_summary(conn, year, month):
    """한 달(KST)의 품목별 수불."""
    start, end = timeutil.month_bounds(year, month)
    return _period_rows(conn, start, end)


def daily_summary(conn, day):
    """하루(KST)의 품목별 수불."""
    start, end = timeutil.day_bounds(day)
    return _period_rows(conn, start, end)


def weekly_summary(conn, day):
    """그날이 든 주의 품목별 수불."""
    start, end = timeutil.week_bounds(day)
    return _period_rows(conn, start, end)


def totals(rows):
    """리포트 행들의 입고, 출고, 조정 합계."""
    return {key: sum(row[key] for row in rows) for key in ("in", "out", "adjust")}


def stock_value(conn):
    """지금 재고의 금액. (품목별 줄, 합계)."""
    lines, total = [], 0
    for sku, qty in legacy_store.stock_table(conn).items():
        if qty <= 0:
            continue
        item = legacy_store.fetch_item(conn, sku)
        amount = money.line_amount(qty, item["unit_cost"])
        lines.append({"sku": sku, "name": item["name"], "qty": qty, "unit_cost": item["unit_cost"], "amount": amount})
        total += amount
    return lines, total


def movement_log(conn, start_day, end_day, sku=None):
    """start_day부터 end_day까지(끝 날 포함)의 기록."""
    start = timeutil.day_bounds(start_day)[0]
    end = timeutil.day_bounds(end_day)[1]
    return MovementsRepo(conn).list_between(start, end, sku=sku)
