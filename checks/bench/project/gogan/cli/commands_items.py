"""품목과 공급처 명령."""
import sys

from gogan.cli import formatting
from gogan.domain.errors import NotFound, ValidationError
from gogan.domain.models import Item, Supplier
from gogan.domain.sku import validate_sku
from gogan.storage import legacy_store
from gogan.storage.db import transaction
from gogan.storage.items_repo import ItemsRepo
from gogan.storage.movements_repo import MovementsRepo
from gogan.storage.suppliers_repo import SuppliersRepo
from gogan.util import timeutil


def register(groups):
    item = groups.add_parser("item", help="품목").add_subparsers(dest="command", metavar="<명령>", required=True)

    add = item.add_parser("add", help="품목을 더한다")
    add.add_argument("sku")
    add.add_argument("name")
    _item_options(add)
    add.set_defaults(run=add_item)

    listing = item.add_parser("list", help="품목 목록")
    listing.add_argument("--all", action="store_true", help="보관한 품목도 보여 준다")
    formatting.add_json_flag(listing)
    listing.set_defaults(run=list_items)

    show = item.add_parser("show", help="품목 하나를 자세히")
    show.add_argument("sku")
    show.set_defaults(run=show_item)

    update = item.add_parser("update", help="품목을 고친다")
    update.add_argument("sku")
    update.add_argument("--name")
    _item_options(update)
    update.set_defaults(run=update_item)

    for name, flag, text in (("archive", True, "품목을 보관한다 (목록에서 빠지고 입출고를 받지 않는다)"), ("unarchive", False, "보관을 푼다")):
        command = item.add_parser(name, help=text)
        command.add_argument("sku")
        command.set_defaults(run=set_archived, archived=flag)

    supplier = groups.add_parser("supplier", help="공급처").add_subparsers(dest="command", metavar="<명령>", required=True)
    add_supplier_parser = supplier.add_parser("add", help="공급처를 더한다")
    add_supplier_parser.add_argument("name")
    add_supplier_parser.add_argument("--lead-days", type=int, default=3, help="발주부터 입고까지 걸리는 날 수")
    add_supplier_parser.add_argument("--contact", default="")
    add_supplier_parser.set_defaults(run=add_supplier)
    supplier.add_parser("list", help="공급처 목록").set_defaults(run=list_suppliers)


def _item_options(parser):
    parser.add_argument("--unit", help="단위 (기본 EA)")
    parser.add_argument("--pack-size", type=int, help="한 박스에 든 낱개 수")
    parser.add_argument("--reorder-point", type=int, help="재주문점")
    parser.add_argument("--reorder-qty", type=int, help="한 번에 발주하는 수량")
    parser.add_argument("--supplier", type=int, help="공급처 번호")
    parser.add_argument("--cost", type=int, help="단가(원)")


def _options(args):
    """적힌 옵션만 품목의 칸 이름으로 모은다."""
    fields = {
        "unit": args.unit.upper() if args.unit else None,
        "pack_size": args.pack_size,
        "reorder_point": args.reorder_point,
        "reorder_qty": args.reorder_qty,
        "supplier_id": args.supplier,
        "unit_cost": args.cost,
    }
    fields = {name: value for name, value in fields.items() if value is not None}
    for name in ("pack_size", "reorder_point", "reorder_qty", "unit_cost"):
        if name in fields and fields[name] < (1 if name == "pack_size" else 0):
            raise ValidationError(f"{name} 값이 너무 작다: {fields[name]}")
    return fields


def add_item(conn, args, config):
    sku = validate_sku(args.sku)
    if not args.name.strip():
        raise ValidationError("이름이 비어 있다")
    fields = _options(args)
    if "supplier_id" in fields:
        SuppliersRepo(conn).get(fields["supplier_id"])
    with transaction(conn):
        ItemsRepo(conn).add(Item(sku=sku, name=args.name, **fields))
    print(f"더했다: {sku}")


def list_items(conn, args, config):
    items = ItemsRepo(conn).list(archived=None if args.all else False)
    stock = MovementsRepo(conn).stock_all()
    if args.json:
        return formatting.emit_json([{**item.as_dict(), "stock": stock.get(item.sku, 0)} for item in items])
    rows = [
        [item.sku, item.name, item.unit, formatting.qty(stock.get(item.sku, 0)), formatting.qty(item.reorder_point), "보관" if item.archived else ""]
        for item in items
    ]
    formatting.emit_table(["SKU", "이름", "단위", "재고", "재주문점", ""], rows, empty="품목이 없다")


def show_item(conn, args, config):
    item = legacy_store.fetch_item(conn, args.sku)
    if item is None:
        raise NotFound(f"없는 품목이다: {args.sku}")
    stock = legacy_store.stock_of(conn, args.sku)
    supplier = legacy_store.supplier_name(conn, item["supplier_id"])
    last = MovementsRepo(conn).last_moved_at(item["sku"])
    print(f"SKU        {item['sku']}")
    print(f"이름       {item['name']}")
    print(f"단위       {item['unit']} (박스 입수 {item['pack_size']})")
    print(f"재고       {formatting.qty(stock)}")
    print(f"재주문점   {formatting.qty(item['reorder_point'])} (발주 수량 {formatting.qty(item['reorder_qty'])})")
    print(f"공급처     {supplier or '-'}")
    print(f"단가       {formatting.won(item['unit_cost'])}")
    print(f"마지막 입출고  {timeutil.format_local(last) if last else '-'}")
    if item["archived"]:
        print("보관한 품목이다")


def update_item(conn, args, config):
    sku = validate_sku(args.sku)
    fields = _options(args)
    if args.name is not None:
        if not args.name.strip():
            raise ValidationError("이름이 비어 있다")
        fields["name"] = args.name.strip()
    if not fields:
        print("고칠 것이 없다", file=sys.stderr)
        return 2
    if "supplier_id" in fields:
        SuppliersRepo(conn).get(fields["supplier_id"])
    with transaction(conn):
        ItemsRepo(conn).update(sku, **fields)
    print(f"고쳤다: {sku}")


def set_archived(conn, args, config):
    sku = validate_sku(args.sku)
    with transaction(conn):
        ItemsRepo(conn).set_archived(sku, args.archived)
    print(f"{'보관했다' if args.archived else '보관을 풀었다'}: {sku}")


def add_supplier(conn, args, config):
    if args.lead_days < 0:
        raise ValidationError("리드타임은 0 이상이어야 한다")
    with transaction(conn):
        supplier = SuppliersRepo(conn).add(Supplier(name=args.name.strip(), lead_days=args.lead_days, contact=args.contact))
    print(f"더했다: {supplier.id} {supplier.name}")


def list_suppliers(conn, args, config):
    rows = [[supplier.id, supplier.name, supplier.lead_days, supplier.contact] for supplier in SuppliersRepo(conn).list()]
    formatting.emit_table(["번호", "이름", "리드타임(일)", "연락처"], rows, empty="공급처가 없다")
