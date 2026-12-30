"""재고 조정. 실사 결과나 파손처럼 입출고가 아닌 까닭으로 재고를 맞출 때 쓴다."""
from gogan.domain.errors import ArchivedItem, InsufficientStock, ValidationError
from gogan.domain.models import Movement
from gogan.domain.sku import validate_sku
from gogan.storage.db import transaction
from gogan.storage.items_repo import ItemsRepo
from gogan.storage.movements_repo import MovementsRepo
from gogan.util import timeutil

REASONS = ("실사", "파손", "분실", "기타")


def adjust(conn, sku, delta, *, reason, note="", at=None):
    """재고를 delta만큼 늘리거나 줄인다. 까닭은 REASONS 가운데 하나다. 재고가 0 아래로 내려가는 조정은 받지 않는다."""
    sku = validate_sku(sku)
    if delta == 0:
        raise ValidationError("조정 수량이 0이다")
    if reason not in REASONS:
        raise ValidationError(f"조정 까닭은 {', '.join(REASONS)} 가운데 하나다: {reason}")
    with transaction(conn):
        item = ItemsRepo(conn).get(sku)
        if item.archived:
            raise ArchivedItem(f"보관한 품목이다: {sku}")
        movements = MovementsRepo(conn)
        stock = movements.stock_of(sku)
        if stock + delta < 0:
            raise InsufficientStock(sku, -delta, stock)
        movement = Movement(
            sku=sku,
            kind="adjust",
            qty=delta,
            occurred_at=timeutil.to_storage(at or timeutil.now()),
            ref=reason,
            note=note,
        )
        return movements.add(movement)


def set_to(conn, sku, counted, *, reason="실사", note="", at=None):
    """재고를 센 수량에 맞춘다. 차이가 없으면 아무것도 적지 않고 None을 돌려준다."""
    sku = validate_sku(sku)
    if counted < 0:
        raise ValidationError(f"센 수량이 0보다 작다: {counted}")
    delta = counted - MovementsRepo(conn).stock_of(sku)
    if delta == 0:
        return None
    return adjust(conn, sku, delta, reason=reason, note=note, at=at)
