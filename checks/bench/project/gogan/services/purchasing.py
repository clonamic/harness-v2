"""발주. 발주서를 만들고, 물건이 오면 입고로 넘긴다."""
from datetime import timedelta

from gogan.domain.errors import ValidationError
from gogan.domain.models import PoLine, PurchaseOrder
from gogan.domain.sku import validate_sku
from gogan.services import receiving
from gogan.storage.db import transaction
from gogan.storage.items_repo import ItemsRepo
from gogan.storage.orders_repo import OrdersRepo
from gogan.storage.suppliers_repo import SuppliersRepo
from gogan.util import timeutil


def expected_date(supplier, today=None):
    """오늘 발주하면 물건이 오는 날. 공급처의 리드타임(일)을 더한다."""
    return (today or timeutil.today()) + timedelta(days=supplier.lead_days)


def create_po(conn, supplier_id, lines, *, now=None):
    """발주서를 만든다. lines는 (sku, qty) 목록이다. 단가는 품목의 단가를 쓴다."""
    if not lines:
        raise ValidationError("발주할 품목이 없다")
    now = now or timeutil.now()
    with transaction(conn):
        supplier = SuppliersRepo(conn).get(supplier_id)
        items = ItemsRepo(conn)
        po_lines = []
        for sku, qty in lines:
            item = items.get(validate_sku(sku))
            if qty <= 0:
                raise ValidationError(f"발주 수량은 0보다 커야 한다: {item.sku}")
            po_lines.append(PoLine(sku=item.sku, qty=qty, unit_cost=item.unit_cost))
        order = PurchaseOrder(
            supplier_id=supplier.id,
            created_at=timeutil.to_storage(now),
            expected_on=expected_date(supplier, timeutil.business_day(now)).isoformat(),
            lines=po_lines,
        )
        return OrdersRepo(conn).add(order)


def receive_po(conn, po_id, *, at=None):
    """발주서의 품목을 전부 입고하고 발주서를 닫는다. 열려 있는 발주서만 받는다."""
    orders = OrdersRepo(conn)
    with transaction(conn):
        order = orders.get(po_id)
        if order.status != "open":
            raise ValidationError(f"열려 있는 발주서가 아니다: {po_id} ({order.status})")
        for line in order.lines:
            receiving.receive(conn, line.sku, line.qty, ref=f"PO-{order.id}", at=at)
        orders.set_status(po_id, "received")
        return orders.get(po_id)


def cancel_po(conn, po_id):
    orders = OrdersRepo(conn)
    with transaction(conn):
        order = orders.get(po_id)
        if order.status != "open":
            raise ValidationError(f"열려 있는 발주서가 아니다: {po_id} ({order.status})")
        orders.set_status(po_id, "cancelled")
        return orders.get(po_id)
