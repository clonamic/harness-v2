"""CSV 가져오기. 품목, 입출고, 주문.

나쁜 줄은 건너뛰고 나머지는 넣는다. 건너뛴 줄은 줄 번호와 까닭을 결과에 담아 끝에 한꺼번에 알린다.
"""
import re
from dataclasses import dataclass, field

from gogan.domain import quantity
from gogan.domain.errors import GoganError
from gogan.domain.models import Movement, Supplier
from gogan.storage import legacy_store
from gogan.storage.db import transaction
from gogan.storage.movements_repo import MovementsRepo
from gogan.storage.suppliers_repo import SuppliersRepo
from gogan.util import csvutil, timeutil

# 품목 파일은 소문자로 올 때가 많아서 대소문자를 가리지 않고 받는다
SKU_SHAPE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9-]*$")
NUMBER_COLUMNS = ("pack_size", "reorder_point", "reorder_qty", "unit_cost")
KINDS = ("in", "out", "adjust")


@dataclass
class ImportResult:
    created: int = 0
    updated: int = 0
    errors: list = field(default_factory=list)  # (줄 번호, 까닭)

    @property
    def skipped(self):
        return len(self.errors)

    def as_dict(self):
        return {"created": self.created, "updated": self.updated, "skipped": self.skipped, "errors": [list(error) for error in self.errors]}


def import_items(conn, path):
    """품목 CSV를 넣는다. 열: sku, name은 꼭 있어야 하고 unit, pack_size, reorder_point, reorder_qty, unit_cost, supplier는 있으면 쓴다.

    이미 있는 SKU는 적힌 칸만 고친다. supplier는 공급처 이름이고, 없는 이름이면 새로 만든다.
    """
    rows = csvutil.read_rows(path, required=("sku", "name"))
    result = ImportResult()
    suppliers = SuppliersRepo(conn)
    with transaction(conn):
        for row in rows:
            sku = row["sku"].strip().upper()
            if not SKU_SHAPE.match(sku) or len(sku) > 24:
                result.errors.append((row["_line"], f"SKU가 규칙에 맞지 않는다: {row['sku']}"))
                continue
            if not row["name"]:
                result.errors.append((row["_line"], "이름이 비어 있다"))
                continue
            data = {"sku": sku, "name": row["name"]}
            if row.get("unit"):
                data["unit"] = row["unit"].upper()
            try:
                for column in NUMBER_COLUMNS:
                    if row.get(column):
                        data[column] = _whole_number(row[column], column)
            except ValueError as error:
                result.errors.append((row["_line"], str(error)))
                continue
            if row.get("supplier"):
                supplier = suppliers.find_by_name(row["supplier"]) or suppliers.add(Supplier(name=row["supplier"]))
                data["supplier_id"] = supplier.id
            if legacy_store.save_item(conn, data):
                result.created += 1
            else:
                result.updated += 1
    return result


def import_movements(conn, path):
    """입출고 CSV를 넣는다. 열: at, sku, kind, qty는 꼭 있어야 하고 ref, note는 있으면 쓴다.

    at은 KST 시각이다. qty는 "12"나 "3BOX"다. 조정(adjust)은 음수도 받는다.
    """
    rows = csvutil.read_rows(path, required=("at", "sku", "kind", "qty"))
    result = ImportResult()
    movements = MovementsRepo(conn)
    with transaction(conn):
        for row in rows:
            try:
                movement = _movement_from_row(conn, row)
            except (GoganError, ValueError) as error:
                result.errors.append((row["_line"], str(error)))
                continue
            movements.add(movement)
            result.created += 1
    return result


def _movement_from_row(conn, row):
    item = legacy_store.fetch_item(conn, row["sku"])
    if item is None:
        raise ValueError(f"없는 품목이다: {row['sku']}")
    kind = row["kind"].lower()
    if kind not in KINDS:
        raise ValueError(f"모르는 종류다: {row['kind']}")
    qty, unit = quantity.parse_quantity(row["qty"], default_unit=item["unit"])
    qty = quantity.to_base(qty, unit, item["pack_size"])
    if kind != "adjust" and qty <= 0:
        raise ValueError(f"수량은 0보다 커야 한다: {row['qty']}")
    if kind == "adjust" and qty == 0:
        raise ValueError("조정 수량이 0이다")
    stock = legacy_store.stock_of(conn, item["sku"])
    if kind == "out" and qty > stock:
        raise ValueError(f"재고가 모자란다: {item['sku']} (요청 {qty}, 재고 {stock})")
    if kind == "adjust" and stock + qty < 0:
        raise ValueError(f"재고가 모자란다: {item['sku']} (조정 {qty}, 재고 {stock})")
    return Movement(
        sku=item["sku"],
        kind=kind,
        qty=qty,
        occurred_at=timeutil.to_storage(timeutil.parse_local(row["at"])),
        ref=row.get("ref", ""),
        note=row.get("note", ""),
    )


def _whole_number(text, column):
    cleaned = text.replace(",", "").strip()
    if not cleaned.isdigit():
        raise ValueError(f"{column}은 0 이상의 정수여야 한다: {text}")
    return int(cleaned)


def import_orders(conn, path):
    """주문 CSV를 출고로 넣는다. 열: order_no, sku, qty는 꼭 있어야 하고 at은 있으면 쓴다(없으면 지금).

    주문 하나는 통째로 나가거나 전혀 안 나간다. 한 품목이라도 재고가 모자라면 그 주문의 줄을 모두 건너뛴다.
    출고 기록의 ref에 주문 번호가 남는다.
    """
    rows = csvutil.read_rows(path, required=("order_no", "sku", "qty"))
    result = ImportResult()
    movements = MovementsRepo(conn)
    orders = {}
    for row in rows:
        orders.setdefault(row["order_no"], []).append(row)
    with transaction(conn):
        for order_no, lines in orders.items():
            try:
                planned = _order_movements(conn, order_no, lines)
            except (GoganError, ValueError) as error:
                result.errors.extend((line["_line"], str(error)) for line in lines)
                continue
            for movement in planned:
                movements.add(movement)
            result.created += len(planned)
    return result


def _order_movements(conn, order_no, lines):
    """주문 하나가 만드는 출고 기록들. 같은 품목은 합친다."""
    wanted, stamp = {}, ""
    for line in lines:
        item = legacy_store.fetch_item(conn, line["sku"])
        if item is None:
            raise ValueError(f"주문 {order_no}: 없는 품목이다: {line['sku']}")
        if item["archived"]:
            raise ValueError(f"주문 {order_no}: 보관한 품목이다: {item['sku']}")
        qty, unit = quantity.parse_quantity(line["qty"], default_unit=item["unit"])
        qty = quantity.to_base(qty, unit, item["pack_size"])
        if qty <= 0:
            raise ValueError(f"주문 {order_no}: 수량은 0보다 커야 한다: {line['qty']}")
        wanted[item["sku"]] = wanted.get(item["sku"], 0) + qty
        stamp = stamp or line.get("at", "")
    for sku, qty in wanted.items():
        stock = legacy_store.stock_of(conn, sku)
        if qty > stock:
            raise ValueError(f"주문 {order_no}: 재고가 모자란다: {sku} (요청 {qty}, 재고 {stock})")
    occurred = timeutil.to_storage(timeutil.parse_local(stamp) if stamp else timeutil.now())
    return [Movement(sku=sku, kind="out", qty=qty, occurred_at=occurred, ref=order_no, note="주문") for sku, qty in wanted.items()]
