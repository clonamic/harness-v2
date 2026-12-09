"""출고."""
from gogan.domain import quantity
from gogan.domain.errors import ArchivedItem, InsufficientStock
from gogan.domain.models import Movement
from gogan.domain.sku import validate_sku
from gogan.storage.db import transaction
from gogan.storage.items_repo import ItemsRepo
from gogan.storage.lots_repo import LotsRepo
from gogan.storage.movements_repo import MovementsRepo
from gogan.util import timeutil


def ship(conn, sku, qty, *, unit="EA", ref="", note="", at=None):
    """품목을 출고한다. 재고보다 많이 내보낼 수 없다. 적힌 기록을 돌려준다.

    로트가 있는 품목은 유통기한이 빠른 로트부터 뺀다.
    """
    sku = validate_sku(sku)
    with transaction(conn):
        item = ItemsRepo(conn).get(sku)
        if item.archived:
            raise ArchivedItem(f"보관한 품목이다: {sku}")
        base = quantity.to_base(quantity.require_positive(qty, "출고 수량"), unit, item.pack_size)
        movements = MovementsRepo(conn)
        available = movements.stock_of(sku)
        if base > available:
            raise InsufficientStock(sku, base, available)
        lot_id = _take_from_lots(conn, sku, base)
        movement = Movement(
            sku=sku,
            kind="out",
            qty=base,
            occurred_at=timeutil.to_storage(at or timeutil.now()),
            ref=ref,
            note=note,
            lot_id=lot_id,
        )
        return movements.add(movement)


def _take_from_lots(conn, sku, qty):
    """유통기한이 빠른 로트부터 qty만큼 뺀다. 처음 손댄 로트의 id를 돌려준다. 로트가 없는 품목이면 None이다."""
    lots = LotsRepo(conn)
    first, left = None, qty
    for lot in lots.open_lots(sku):
        if left <= 0:
            break
        taken = min(lot.qty, left)
        lots.take(lot.id, taken)
        left -= taken
        if first is None:
            first = lot.id
    return first


def can_ship(conn, sku, qty):
    """그 수량(낱개)을 내보낼 수 있는가."""
    return MovementsRepo(conn).stock_of(validate_sku(sku)) >= qty


def ship_many(conn, lines, *, ref="", at=None):
    """여러 품목을 한 번에 출고한다. 하나라도 모자라면 전부 되돌린다. lines는 (sku, qty) 목록이다."""
    with transaction(conn):
        return [ship(conn, sku, qty, ref=ref, at=at) for sku, qty in lines]
