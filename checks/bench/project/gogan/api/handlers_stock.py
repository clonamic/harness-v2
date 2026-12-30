"""재고와 입출고 API."""
from gogan.api import serializers
from gogan.domain import quantity
from gogan.domain.errors import ValidationError
from gogan.domain.sku import normalize_sku
from gogan.services import adjustments, receiving, shipping
from gogan.storage.items_repo import ItemsRepo
from gogan.storage.movements_repo import MovementsRepo
from gogan.util import timeutil


def list_stock(conn, query, body):
    """GET /api/stock  쓰고 있는 품목의 재고."""
    stock = MovementsRepo(conn).stock_all()
    items = ItemsRepo(conn).list(archived=False)
    return 200, [{"sku": item.sku, "name": item.name, "unit": item.unit, "stock": stock.get(item.sku, 0)} for item in items]


def get_stock(conn, query, body, sku):
    """GET /api/stock/<sku>"""
    key = normalize_sku(sku)
    stock = MovementsRepo(conn).stock_all()
    names = {item.sku: item for item in ItemsRepo(conn).list()}
    item = names[key]
    return 200, {"sku": key, "name": item.name, "unit": item.unit, "stock": stock.get(key, 0)}


def list_movements(conn, query, body):
    """GET /api/movements?date=YYYY-MM-DD&sku=...  그날(KST)의 기록. date를 안 주면 오늘이다."""
    day = timeutil.parse_day(query["date"]) if query.get("date") else timeutil.today()
    start, end = timeutil.day_bounds(day)
    sku = normalize_sku(query["sku"]) if query.get("sku") else None
    rows = MovementsRepo(conn).list_between(start, end, sku=sku)
    return 200, [serializers.movement(row) for row in rows]


def create_movement(conn, query, body):
    """POST /api/movements  {"sku": ..., "kind": "in"|"out"|"adjust", "qty": ..., "unit"?, "ref"?, "note"?, "at"?, "reason"?}

    qty는 정수이거나 "3BOX" 같은 글이다. at은 KST 시각이고 없으면 지금이다.
    """
    if not isinstance(body, dict):
        raise ValidationError("JSON 객체를 보내야 한다")
    for name in ("sku", "kind", "qty"):
        if name not in body:
            raise ValidationError(f"{name}이 없다")
    kind = str(body["kind"]).lower()
    qty, unit = quantity.parse_quantity(body["qty"], default_unit=str(body.get("unit", "EA")))
    at = timeutil.parse_local(body["at"]) if body.get("at") else None
    common = {"ref": str(body.get("ref", "")), "note": str(body.get("note", "")), "at": at}
    if kind == "in":
        movement = receiving.receive(conn, body["sku"], qty, unit=unit, lot_no=body.get("lot_no"), expires_on=body.get("expires_on"), **common)
    elif kind == "out":
        movement = shipping.ship(conn, body["sku"], qty, unit=unit, **common)
    elif kind == "adjust":
        movement = adjustments.adjust(conn, body["sku"], qty, reason=str(body.get("reason", "기타")), note=common["note"], at=at)
    else:
        raise ValidationError(f"모르는 종류다: {body['kind']}")
    return 201, serializers.movement(movement)
