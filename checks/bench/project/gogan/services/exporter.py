"""CSV 내보내기."""
from gogan.storage import legacy_store
from gogan.storage.movements_repo import MovementsRepo
from gogan.util import csvutil, timeutil

ITEM_HEADERS = ["sku", "name", "unit", "pack_size", "reorder_point", "reorder_qty", "supplier_id", "unit_cost", "stock"]
MOVEMENT_HEADERS = ["at", "sku", "kind", "qty", "ref", "note"]
EARLIEST = "0001-01-01T00:00:00Z"
LATEST = "9999-12-31T23:59:59Z"


def item_rows(conn):
    """내보낼 품목 행. 쓰고 있는 품목만, SKU순이다."""
    stock = legacy_store.stock_table(conn)
    rows = []
    for item in legacy_store.fetch_items(conn):
        row = {name: item[name] for name in ITEM_HEADERS if name in item}
        row["supplier_id"] = "" if item["supplier_id"] is None else item["supplier_id"]
        row["stock"] = stock.get(item["sku"], 0)
        rows.append(row)
    return rows


def export_items(conn, path):
    """품목과 지금 재고를 CSV로 쓴다. 쓴 행 수를 돌려준다."""
    return csvutil.write_rows(path, ITEM_HEADERS, item_rows(conn))


def movement_rows(conn, start_day=None, end_day=None):
    """내보낼 입출고 행. 날짜를 주면 그 기간(끝 날 포함)만이다. 시각은 KST로 적는다."""
    start = timeutil.day_bounds(start_day)[0] if start_day else EARLIEST
    end = timeutil.day_bounds(end_day)[1] if end_day else LATEST
    rows = []
    for movement in MovementsRepo(conn).list_between(start, end):
        rows.append(
            {
                "at": timeutil.format_local(movement.occurred_at),
                "sku": movement.sku,
                "kind": movement.kind,
                "qty": movement.qty,
                "ref": movement.ref,
                "note": movement.note,
            }
        )
    return rows


def export_movements(conn, path, start_day=None, end_day=None):
    """입출고 기록을 CSV로 쓴다. 다시 가져올 수 있는 모양이다."""
    return csvutil.write_rows(path, MOVEMENT_HEADERS, movement_rows(conn, start_day, end_day))
