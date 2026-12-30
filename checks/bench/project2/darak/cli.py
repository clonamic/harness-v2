"""명령줄. 종료 코드는 성공 0, 처리 오류 1, 잘못된 사용법 2다."""
import argparse
import json
import sys

from darak import __version__, bookings, clock, coupons, doorlog, ledger, members, pricing, receipts, reports, rooms, seed, settings, settle
from darak.models import POSTPAID, PREPAID
from darak.store import NotFound, Store, opened


def _print_json(value):
    print(json.dumps(value, ensure_ascii=False, indent=1))


def _span(start_text, end_text):
    start = clock.parse(start_text)
    return start, clock.resolve_end(start, end_text)


def build_parser():
    parser = argparse.ArgumentParser(prog="darak", description="스터디룸과 회의실 예약")
    parser.add_argument("--data", help="자료 파일 (기본: DARAK_DATA나 darak.toml의 경로)")
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="command", required=True)

    room = sub.add_parser("room").add_subparsers(dest="action", required=True)
    add = room.add_parser("add")
    add.add_argument("room_id")
    add.add_argument("name")
    add.add_argument("--hourly", type=int, required=True, help="시간당 요금(원)")
    add.add_argument("--capacity", type=int, default=4)
    listing = room.add_parser("list")
    listing.add_argument("--all", action="store_true", help="예약을 받지 않는 방도 본다")
    listing.add_argument("--json", action="store_true")
    room.add_parser("retire").add_argument("room_id")

    member = sub.add_parser("member").add_subparsers(dest="action", required=True)
    add = member.add_parser("add")
    add.add_argument("member_id")
    add.add_argument("name")
    add.add_argument("--phone", default="")
    add.add_argument("--postpaid", action="store_true", help="후불 회원 (월말 정산)")
    member.add_parser("list").add_argument("--json", action="store_true")

    coupon = sub.add_parser("coupon").add_subparsers(dest="action", required=True)
    add = coupon.add_parser("add")
    add.add_argument("code")
    kind = add.add_mutually_exclusive_group(required=True)
    kind.add_argument("--amount", type=int)
    kind.add_argument("--percent", type=int)
    add.add_argument("--expires", help="YYYY-MM-DD (그날까지)")
    coupon.add_parser("list").add_argument("--json", action="store_true")

    for name in ("book", "quote"):
        command = sub.add_parser(name)
        command.add_argument("room_id")
        if name == "book":
            command.add_argument("member_id")
        command.add_argument("start", help='"YYYY-MM-DD HH:MM"')
        command.add_argument("end", help='"HH:MM" 또는 "YYYY-MM-DD HH:MM"')
        if name == "book":
            command.add_argument("--coupon")
        command.add_argument("--json", action="store_true")

    booking = sub.add_parser("booking").add_subparsers(dest="action", required=True)
    show = booking.add_parser("show")
    show.add_argument("booking_id", type=int)
    show.add_argument("--json", action="store_true")
    listing = booking.add_parser("list")
    listing.add_argument("--date", help="YYYY-MM-DD")
    listing.add_argument("--member")
    listing.add_argument("--json", action="store_true")

    sub.add_parser("receipt").add_argument("booking_id", type=int)
    extend = sub.add_parser("extend")
    extend.add_argument("booking_id", type=int)
    extend.add_argument("end", help='"HH:MM"')
    checkout = sub.add_parser("checkout")
    checkout.add_argument("booking_id", type=int)
    checkout.add_argument("--at", help='"HH:MM" 또는 "YYYY-MM-DD HH:MM" (기본: 지금)')
    cancel = sub.add_parser("cancel")
    cancel.add_argument("booking_id", type=int)
    cancel.add_argument("--json", action="store_true")

    sub.add_parser("doorlog", help="출입 기록으로 후불 예약 체크아웃").add_argument("path")
    command = sub.add_parser("settle", help="후불 회원의 월말 정산")
    command.add_argument("month", help="YYYY-MM")
    command.add_argument("--json", action="store_true")
    report = sub.add_parser("report").add_subparsers(dest="action", required=True)
    command = report.add_parser("usage")
    command.add_argument("month", help="YYYY-MM")
    command.add_argument("--json", action="store_true")
    command = sub.add_parser("ledger").add_subparsers(dest="action", required=True).add_parser("list")
    command.add_argument("--booking", type=int)
    command.add_argument("--json", action="store_true")

    sub.add_parser("load", help="예시 자료 넣기").add_argument("path")
    serve = sub.add_parser("serve")
    web = settings.load()["web"]
    serve.add_argument("--host", default=web["host"])
    serve.add_argument("--port", type=int, default=web["port"])
    return parser


def run(args):
    path = settings.data_path(args.data)
    command = args.command

    if command == "room":
        if args.action == "list":
            found = rooms.listing(Store(path), args.all)
            if args.json:
                return _print_json([room.to_dict() for room in found])
            for room in found:
                print(f"{room.id:<4} {room.name:<12} {room.capacity}명  {room.hourly:,}원/시간{'' if room.active else '  (예약 안 받음)'}")
            return
        with opened(path) as store:
            if args.action == "add":
                rooms.add(store, args.room_id, args.name, args.hourly, args.capacity)
            else:
                rooms.retire(store, args.room_id)
        return

    if command == "member":
        if args.action == "list":
            found = sorted(Store(path).all("members"), key=lambda member: member.id)
            if args.json:
                return _print_json([member.to_dict() for member in found])
            for member in found:
                print(f"{member.id:<8} {member.name:<8} {member.phone:<14} {'후불' if member.plan == POSTPAID else '선불'}")
            return
        with opened(path) as store:
            members.add(store, args.member_id, args.name, args.phone, POSTPAID if args.postpaid else PREPAID)
        return

    if command == "coupon":
        if args.action == "list":
            found = Store(path).all("coupons")
            if args.json:
                return _print_json([coupon.to_dict() for coupon in found])
            for coupon in found:
                value = f"{coupon.value}%" if coupon.kind == "percent" else f"{coupon.value:,}원"
                print(f"{coupon.code:<12} {value:>8}  {coupon.expires or '기한 없음'}  {'쓴 예약 ' + str(coupon.used_by) if coupon.used_by else '안 씀'}")
            return
        with opened(path) as store:
            kind, value = ("amount", args.amount) if args.amount is not None else ("percent", args.percent)
            coupons.add(store, args.code, kind, value, args.expires)
        return

    if command == "quote":
        start, end = _span(args.start, args.end)
        found = pricing.quote(rooms.get(Store(path), args.room_id), start, end)
        if args.json:
            return _print_json(found)
        print(f"{found['minutes']}분, {found['slots']}단위, {found['price']:,}원")
        return

    if command == "book":
        start, end = _span(args.start, args.end)
        with opened(path) as store:
            booking = bookings.create(store, args.room_id, args.member_id, start, end, args.coupon)
        if args.json:
            return _print_json(booking.to_dict())
        print(f"{booking.id}번 예약: {booking.room} {booking.start}~{booking.end[-5:]}, {booking.price - booking.discount:,}원")
        return

    if command == "booking":
        store = Store(path)
        if args.action == "show":
            booking = bookings.get(store, args.booking_id)
            if args.json:
                return _print_json(booking.to_dict())
            print(receipts.render(booking, rooms.get(store, booking.room), members.get(store, booking.member)))
            return
        found = bookings.listing(store, args.date, args.member)
        if args.json:
            return _print_json([booking.to_dict() for booking in found])
        for booking in found:
            print(f"{booking.id:>4}  {booking.room:<4} {booking.start}~{booking.end[-5:]}  {booking.member:<8} {booking.status}")
        return

    if command == "receipt":
        store = Store(path)
        booking = bookings.get(store, args.booking_id)
        print(receipts.render(booking, rooms.get(store, booking.room), members.get(store, booking.member)))
        return

    if command == "extend":
        with opened(path) as store:
            booking = bookings.get(store, args.booking_id)
            booking, extra = bookings.extend(store, args.booking_id, clock.resolve_end(clock.parse(booking.start), args.end))
        print(f"{booking.id}번 예약을 {booking.end[-5:]}까지 늘렸다. 더 낸 금액 {extra:,}원")
        return

    if command == "checkout":
        with opened(path) as store:
            booking = bookings.get(store, args.booking_id)
            at = clock.resolve_end(clock.parse(booking.start), args.at) if args.at else None
            booking = bookings.checkout(store, args.booking_id, at)
        print(f"{booking.id}번 예약 체크아웃 {booking.checkout}")
        return

    if command == "cancel":
        with opened(path) as store:
            result = bookings.cancel(store, args.booking_id)
        if args.json:
            return _print_json(result)
        print(f"{result['booking']}번 예약을 취소했다. 수수료 {result['rate']}% {result['fee']:,}원, 환불 {result['refund']:,}원")
        return

    if command == "doorlog":
        with opened(path) as store:
            done, skipped = doorlog.import_file(store, args.path)
        print(f"체크아웃 {len(done)}건")
        for number, why in skipped:
            print(f"  {number}번째 줄 건너뜀: {why}")
        return

    if command == "settle":
        with opened(path) as store:
            made = settle.run(store, args.month)
        if args.json:
            return _print_json([invoice.to_dict() for invoice in made])
        for invoice in made:
            print(f"{invoice.member:<8} {invoice.month}  {len(invoice.lines)}건  {invoice.total:,}원")
        if not made:
            print("정산할 후불 이용이 없다")
        return

    if command == "report":
        found = reports.usage(Store(path), args.month)
        if args.json:
            return _print_json(found)
        print(f"{found['month']} 이용")
        for row in found["rows"]:
            print(f"  {row['room']:<4} {row['bookings']}건 {receipts.duration(row['minutes'])}")
        print(f"결제 {found['charged']:,}원, 환불 {found['refunded']:,}원, 후불 청구 {found['invoiced']:,}원")
        return

    if command == "ledger":
        found = ledger.for_booking(Store(path), args.booking) if args.booking else Store(path).all("ledger")
        if args.json:
            return _print_json([entry.to_dict() for entry in found])
        for entry in found:
            print(f"{entry.at}  {entry.kind:<7} {entry.amount:>9,}원  예약 {entry.booking or '-'}  {entry.note}")
        return

    if command == "load":
        with opened(path) as store:
            counts = seed.load(store, args.path)
        print(f"방 {counts['rooms']}개, 회원 {counts['members']}명, 쿠폰 {counts['coupons']}장을 넣었다")
        return

    if command == "serve":
        from darak import web

        web.serve(args.host, args.port)


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        run(args)
    except (ValueError, NotFound) as error:
        print(f"오류: {error}", file=sys.stderr)
        return 1
    return 0
