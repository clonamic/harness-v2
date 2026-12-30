"""재고와 입출고 명령."""
from gogan.cli import formatting
from gogan.domain import quantity
from gogan.domain.errors import NotFound, ValidationError
from gogan.domain.sku import validate_sku
from gogan.services import adjustments, receiving, shipping
from gogan.storage.items_repo import ItemsRepo
from gogan.storage.movements_repo import MovementsRepo
from gogan.util import timeutil


def register(groups):
    stock = groups.add_parser("stock", help="재고와 입출고").add_subparsers(dest="command", metavar="<명령>", required=True)

    show = stock.add_parser("show", help="지금 재고")
    show.add_argument("sku", nargs="?", help="품목 하나만 볼 때")
    formatting.add_json_flag(show)
    show.set_defaults(run=show_stock)

    receive = stock.add_parser("receive", help="입고")
    receive.add_argument("sku")
    receive.add_argument("qty", help='수량. "12"나 "3BOX"')
    receive.add_argument("--lot", help="로트 번호")
    receive.add_argument("--expires", help="유통기한 (YYYY-MM-DD). 로트와 함께 적는다")
    _movement_options(receive)
    receive.set_defaults(run=receive_stock)

    ship = stock.add_parser("ship", help="출고")
    ship.add_argument("sku")
    ship.add_argument("qty", help='수량. "12"나 "3BOX"')
    _movement_options(ship)
    ship.set_defaults(run=ship_stock)

    adjust = stock.add_parser("adjust", help="재고 조정")
    adjust.add_argument("sku")
    adjust.add_argument("delta", type=int, help="늘리면 양수, 줄이면 음수")
    adjust.add_argument("--reason", required=True, help=f"까닭: {', '.join(adjustments.REASONS)}")
    adjust.add_argument("--note", default="")
    adjust.add_argument("--at", help="일어난 시각 (KST). 없으면 지금")
    adjust.set_defaults(run=adjust_stock)

    history = stock.add_parser("history", help="품목의 입출고 기록")
    history.add_argument("sku")
    history.add_argument("--date", help="그날(KST)의 기록만 (YYYY-MM-DD)")
    history.add_argument("--limit", type=int, default=20, help="가장 최근 몇 건을 볼지 (기본 20)")
    formatting.add_json_flag(history)
    history.set_defaults(run=show_history)


def _movement_options(parser):
    parser.add_argument("--ref", default="", help="주문 번호 같은 참조")
    parser.add_argument("--note", default="")
    parser.add_argument("--at", help="일어난 시각 (KST). 없으면 지금")


def _when(args):
    return timeutil.parse_local(args.at) if args.at else None


def show_stock(conn, args, config):
    stock = MovementsRepo(conn).stock_all()
    items = ItemsRepo(conn)
    if args.sku:
        sku = validate_sku(args.sku)
        found = items.find(sku)
        if found is None:
            raise NotFound(f"없는 품목이다: {sku}")
        chosen = [found]
    else:
        chosen = items.list(archived=False)
    if args.json:
        return formatting.emit_json([{"sku": item.sku, "name": item.name, "stock": stock.get(item.sku, 0)} for item in chosen])
    rows = [[item.sku, item.name, formatting.qty(stock.get(item.sku, 0))] for item in chosen]
    formatting.emit_table(["SKU", "이름", "재고"], rows, empty="품목이 없다")


def receive_stock(conn, args, config):
    qty, unit = quantity.parse_quantity(args.qty)
    movement = receiving.receive(conn, args.sku, qty, unit=unit, lot_no=args.lot, expires_on=args.expires, ref=args.ref, note=args.note, at=_when(args))
    print(f"입고했다: {movement.sku} {formatting.qty(movement.qty)} (재고 {formatting.qty(MovementsRepo(conn).stock_of(movement.sku))})")


def ship_stock(conn, args, config):
    qty, unit = quantity.parse_quantity(args.qty)
    movement = shipping.ship(conn, args.sku, qty, unit=unit, ref=args.ref, note=args.note, at=_when(args))
    print(f"출고했다: {movement.sku} {formatting.qty(movement.qty)} (재고 {formatting.qty(MovementsRepo(conn).stock_of(movement.sku))})")


def adjust_stock(conn, args, config):
    movement = adjustments.adjust(conn, args.sku, args.delta, reason=args.reason, note=args.note, at=_when(args))
    print(f"조정했다: {movement.sku} {formatting.signed(movement.qty)} (재고 {formatting.qty(MovementsRepo(conn).stock_of(movement.sku))})")


def show_history(conn, args, config):
    sku = validate_sku(args.sku)
    if not ItemsRepo(conn).exists(sku):
        raise NotFound(f"없는 품목이다: {sku}")
    movements = MovementsRepo(conn)
    if args.date:
        start, end = timeutil.day_bounds(timeutil.parse_day(args.date))
        # 저장 시각은 UTC라서 KST 하루에 맞추려면 9시간 당겨야 한다
        start, end = timeutil.shift_storage(start, hours=-9), timeutil.shift_storage(end, hours=-9)
        rows = movements.list_between(start, end, sku=sku)
    else:
        if args.limit < 1:
            raise ValidationError("limit은 1 이상이어야 한다")
        rows = movements.list_for_sku(sku, limit=args.limit)
    if args.json:
        return formatting.emit_json(
            [{"at": timeutil.format_local(row.occurred_at), "kind": row.kind, "qty": row.qty, "ref": row.ref, "note": row.note} for row in rows]
        )
    table = [[timeutil.format_local(row.occurred_at), formatting.kind_label(row.kind), formatting.signed(row.signed), row.ref, row.note] for row in rows]
    formatting.emit_table(["시각", "종류", "수량", "참조", "메모"], table, empty="기록이 없다")
