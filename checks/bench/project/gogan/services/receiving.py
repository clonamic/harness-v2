"""입고."""
from gogan.domain import quantity
from gogan.domain.errors import ArchivedItem, ValidationError
from gogan.domain.models import Movement
from gogan.domain.sku import validate_sku
from gogan.storage.db import transaction
from gogan.storage.items_repo import ItemsRepo
from gogan.storage.lots_repo import LotsRepo
from gogan.storage.movements_repo import MovementsRepo
from gogan.util import timeutil


def receive(conn, sku, qty, *, unit="EA", lot_no=None, expires_on=None, ref="", note="", at=None):
    """품목을 입고한다. 박스 단위로 적으면 낱개로 바꿔 적는다. 적힌 기록을 돌려준다.

    lot_no를 주면 그 로트에 수량을 더한다. expires_on은 YYYY-MM-DD다.
    at은 일어난 시각이다. 없으면 지금이다.
    """
    sku = validate_sku(sku)
    if expires_on and not lot_no:
        raise ValidationError("유통기한은 로트 번호와 함께 적는다")
    if expires_on:
        try:
            expires_on = timeutil.parse_day(expires_on).isoformat()
        except ValueError as error:
            raise ValidationError(str(error)) from None
    with transaction(conn):
        item = ItemsRepo(conn).get(sku)
        if item.archived:
            raise ArchivedItem(f"보관한 품목이다: {sku}")
        base = quantity.to_base(quantity.require_positive(qty, "입고 수량"), unit, item.pack_size)
        lot_id = None
        if lot_no:
            lot_id = LotsRepo(conn).add_qty(sku, lot_no.strip(), base, expires_on).id
        movement = Movement(
            sku=sku,
            kind="in",
            qty=base,
            occurred_at=timeutil.to_storage(at or timeutil.now()),
            ref=ref,
            note=note,
            lot_id=lot_id,
        )
        return MovementsRepo(conn).add(movement)


def receive_many(conn, lines, *, ref="", at=None):
    """여러 품목을 한 번에 입고한다. 하나라도 안 되면 전부 되돌린다. lines는 (sku, qty) 목록이다."""
    with transaction(conn):
        return [receive(conn, sku, qty, ref=ref, at=at) for sku, qty in lines]
