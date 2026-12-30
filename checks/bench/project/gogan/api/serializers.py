"""API가 내보내는 모양."""
from gogan.util import timeutil


def item(item, stock=None):
    data = {
        "sku": item.sku,
        "name": item.name,
        "unit": item.unit,
        "pack_size": item.pack_size,
        "reorder_point": item.reorder_point,
        "reorder_qty": item.reorder_qty,
        "supplier_id": item.supplier_id,
        "unit_cost": item.unit_cost,
        "archived": item.archived,
    }
    if stock is not None:
        data["stock"] = stock
    return data


def item_row(row, stock=None):
    """옛 저장 함수가 주는 딕셔너리 행을 같은 모양으로 바꾼다."""
    data = {name: row[name] for name in ("sku", "name", "unit", "pack_size", "reorder_point", "reorder_qty", "supplier_id", "unit_cost", "archived")}
    if stock is not None:
        data["stock"] = stock
    return data


def movement(movement):
    return {
        "id": movement.id,
        "sku": movement.sku,
        "kind": movement.kind,
        "qty": movement.qty,
        "at": timeutil.format_local(movement.occurred_at),
        "occurred_at": movement.occurred_at,
        "ref": movement.ref,
        "note": movement.note,
    }


def boolean(text, default=None):
    """쿼리 문자열의 참거짓. "1", "true", "yes"는 참, "0", "false", "no"는 거짓이다."""
    if text is None or text == "":
        return default
    lowered = str(text).lower()
    if lowered in ("1", "true", "yes", "y"):
        return True
    if lowered in ("0", "false", "no", "n"):
        return False
    raise ValueError(f"참거짓을 읽을 수 없다: {text}")
