"""알림에 쓰는 조회. 재고 부족과 유통기한 임박."""
from datetime import timedelta

from gogan.storage.items_repo import ItemsRepo
from gogan.storage.lots_repo import LotsRepo
from gogan.storage.movements_repo import MovementsRepo
from gogan.util import timeutil


def low_stock(conn):
    """재고가 재주문점 아래로 내려간 품목. 재주문점이 0인 품목과 보관한 품목은 보지 않는다."""
    stock = MovementsRepo(conn).stock_all()
    rows = []
    for item in ItemsRepo(conn).list(archived=False):
        if item.reorder_point <= 0:
            continue
        qty = stock.get(item.sku, 0)
        if qty < item.reorder_point:
            rows.append(
                {
                    "sku": item.sku,
                    "name": item.name,
                    "stock": qty,
                    "reorder_point": item.reorder_point,
                    "shortage": item.reorder_point - qty,
                }
            )
    return rows


def expiring_lots(conn, today=None, within_days=14):
    """오늘부터 within_days일 안에 유통기한이 오는 로트. 이미 지난 로트도 들어간다. 남은 날이 적은 순이다."""
    today = today or timeutil.today()
    limit = today + timedelta(days=within_days)
    names = {item.sku: item.name for item in ItemsRepo(conn).list()}
    rows = []
    for lot in LotsRepo(conn).expiring_until(limit.isoformat()):
        expires = timeutil.parse_day(lot.expires_on)
        rows.append(
            {
                "sku": lot.sku,
                "name": names.get(lot.sku, ""),
                "lot_no": lot.lot_no,
                "qty": lot.qty,
                "expires_on": lot.expires_on,
                "days_left": timeutil.days_between(today, expires),
            }
        )
    return rows


def summary_line(conn, today=None, within_days=14):
    """한 줄 요약. 서버의 상태 확인과 주기 작업 로그에 쓴다."""
    low = len(low_stock(conn))
    expiring = len(expiring_lots(conn, today, within_days))
    return f"재고 부족 {low}건, 유통기한 임박 {expiring}건"
