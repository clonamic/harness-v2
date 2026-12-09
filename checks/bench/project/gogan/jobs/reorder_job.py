"""발주 제안 작업. 재주문점 이하로 내려간 품목을 찾아 제안하고, 시키면 공급처별 발주서까지 만든다."""
from gogan.domain import reorder
from gogan.services import purchasing
from gogan.storage import legacy_store
from gogan.storage.orders_repo import OrdersRepo
from gogan.util import log

logger = log.get("jobs.reorder")


def suggestions(conn):
    """지금 발주가 필요한 품목의 제안. SKU순이다."""
    stock = legacy_store.stock_table(conn)
    found = []
    for item in legacy_store.fetch_items(conn):
        suggestion = reorder.suggest(item, stock[item["sku"]], legacy_store.supplier_name(conn, item["supplier_id"]))
        if suggestion is not None:
            found.append(suggestion)
    return found


def run(conn, *, dry_run=True):
    """제안을 구한다. dry_run이 거짓이면 발주서를 만든다.

    공급처가 없는 품목과 이미 열린 발주서에 든 품목은 발주서에 넣지 않는다.
    {"suggestions": [...], "orders": [발주서 번호...]}를 돌려준다.
    """
    found = suggestions(conn)
    orders = []
    if not dry_run:
        already = OrdersRepo(conn).open_skus()
        for supplier_id, group in reorder.group_by_supplier(found).items():
            lines = [(suggestion.sku, suggestion.qty) for suggestion in group if suggestion.sku not in already]
            if supplier_id is None or not lines:
                continue
            order = purchasing.create_po(conn, supplier_id, lines)
            logger.info("발주서 %s: 공급처 %s, %s줄", order.id, supplier_id, len(lines))
            orders.append(order.id)
    return {"suggestions": [suggestion.as_dict() for suggestion in found], "orders": orders}


def format_lines(rows):
    """제안을 사람이 읽는 줄로 바꾼다. rows는 run()이 돌려준 suggestions다."""
    lines = []
    for row in rows:
        supplier = f" ({row['supplier_name']})" if row["supplier_name"] else " (공급처 없음)"
        lines.append(f"{row['sku']}  {row['name']}  재고 {row['stock']:,} / 재주문점 {row['reorder_point']:,} → 발주 {row['qty']:,}{supplier}")
    return lines
