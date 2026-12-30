"""발주서 명령."""
from gogan.cli import formatting
from gogan.domain.errors import ValidationError
from gogan.services import purchasing
from gogan.storage.orders_repo import OrdersRepo
from gogan.storage.suppliers_repo import SuppliersRepo


def register(groups):
    po = groups.add_parser("po", help="발주서").add_subparsers(dest="command", metavar="<명령>", required=True)

    create = po.add_parser("create", help="발주서를 만든다")
    create.add_argument("supplier", type=int, help="공급처 번호")
    create.add_argument("lines", nargs="+", metavar="SKU:수량")
    create.set_defaults(run=create_po)

    listing = po.add_parser("list", help="발주서 목록")
    listing.add_argument("--status", choices=("open", "received", "cancelled"))
    formatting.add_json_flag(listing)
    listing.set_defaults(run=list_pos)

    for name, text, run in (("receive", "발주서의 품목을 입고하고 닫는다", receive_po), ("cancel", "발주서를 취소한다", cancel_po)):
        command = po.add_parser(name, help=text)
        command.add_argument("id", type=int)
        command.set_defaults(run=run)


def parse_lines(texts):
    """ "A-100:24" 꼴을 (sku, qty)로 읽는다."""
    lines = []
    for text in texts:
        sku, separator, qty = text.rpartition(":")
        if not separator or not qty.isdigit():
            raise ValidationError(f"SKU:수량 꼴이 아니다: {text}")
        lines.append((sku, int(qty)))
    return lines


def create_po(conn, args, config):
    order = purchasing.create_po(conn, args.supplier, parse_lines(args.lines))
    print(f"발주서 {order.id}번을 만들었다 (입고 예정 {order.expected_on}, {formatting.won(order.total)})")


def list_pos(conn, args, config):
    orders = OrdersRepo(conn).list(args.status)
    if args.json:
        return formatting.emit_json([order.as_dict() for order in orders])
    names = SuppliersRepo(conn).names()
    rows = [
        [order.id, names.get(order.supplier_id, ""), order.status, order.expected_on or "", len(order.lines), formatting.won(order.total)]
        for order in orders
    ]
    formatting.emit_table(["번호", "공급처", "상태", "입고 예정", "줄 수", "금액"], rows, empty="발주서가 없다")


def receive_po(conn, args, config):
    order = purchasing.receive_po(conn, args.id)
    print(f"발주서 {order.id}번을 입고했다 ({len(order.lines)}줄)")


def cancel_po(conn, args, config):
    order = purchasing.cancel_po(conn, args.id)
    print(f"발주서 {order.id}번을 취소했다")
