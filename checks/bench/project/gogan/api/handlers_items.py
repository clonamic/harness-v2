"""품목 API."""
import re

from gogan.api import serializers
from gogan.domain.errors import NotFound, ValidationError
from gogan.domain.models import Item
from gogan.storage import legacy_store
from gogan.storage.db import transaction
from gogan.storage.items_repo import EDITABLE, ItemsRepo
from gogan.storage.movements_repo import MovementsRepo

SKU_OK = re.compile(r"^[A-Z0-9-]{1,24}$")
NUMBER_FIELDS = ("pack_size", "reorder_point", "reorder_qty", "unit_cost")


def list_items(conn, query, body):
    """GET /api/items?archived=0|1  archived를 안 주면 전부다."""
    archived = serializers.boolean(query.get("archived"))
    stock = MovementsRepo(conn).stock_all()
    items = ItemsRepo(conn).list(archived=archived)
    return 200, [serializers.item(item, stock.get(item.sku, 0)) for item in items]


def get_item(conn, query, body, sku):
    """GET /api/items/<sku>"""
    row = legacy_store.fetch_item(conn, sku)
    if row is None:
        raise NotFound(f"없는 품목이다: {sku}")
    return 200, serializers.item_row(row, legacy_store.stock_of(conn, sku))


def create_item(conn, query, body):
    """POST /api/items  {"sku": ..., "name": ..., ...}"""
    data = _body(body)
    sku = str(data.get("sku", "")).strip().upper()
    if not SKU_OK.match(sku):
        raise ValidationError(f"SKU가 규칙에 맞지 않는다: {data.get('sku')}")
    name = str(data.get("name", "")).strip()
    if not name:
        raise ValidationError("이름이 비어 있다")
    item = Item(sku=sku, name=name, unit=str(data.get("unit", "EA")).upper(), supplier_id=data.get("supplier_id"))
    for field in NUMBER_FIELDS:
        if field in data:
            setattr(item, field, _whole(data[field], field))
    if item.pack_size < 1:
        raise ValidationError("pack_size는 1 이상이어야 한다")
    with transaction(conn):
        ItemsRepo(conn).add(item)
    return 201, serializers.item(item, 0)


def update_item(conn, query, body, sku):
    """PATCH /api/items/<sku>  고칠 칸만 보낸다."""
    data = _body(body)
    unknown = [name for name in data if name not in EDITABLE]
    if unknown:
        raise ValidationError(f"고칠 수 없는 칸이다: {', '.join(unknown)}")
    changes = {}
    for name, value in data.items():
        if name in NUMBER_FIELDS:
            changes[name] = _whole(value, name)
        elif name == "name":
            if not str(value).strip():
                raise ValidationError("이름이 비어 있다")
            changes[name] = str(value).strip()
        else:
            changes[name] = value
    key = sku.strip().upper()
    with transaction(conn):
        item = ItemsRepo(conn).update(key, **changes)
    return 200, serializers.item(item, MovementsRepo(conn).stock_of(key))


def _body(body):
    if not isinstance(body, dict):
        raise ValidationError("JSON 객체를 보내야 한다")
    return body


def _whole(value, field):
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValidationError(f"{field}은 0 이상의 정수여야 한다: {value!r}")
    return value
