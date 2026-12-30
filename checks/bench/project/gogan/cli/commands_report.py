"""리포트 명령."""
from gogan.cli import formatting
from gogan.domain import valuation
from gogan.services import alerts, reports
from gogan.util import timeutil

PERIOD_HEADERS = ["SKU", "이름", "기초", "입고", "출고", "조정", "기말"]


def register(groups):
    report = groups.add_parser("report", help="리포트").add_subparsers(dest="command", metavar="<명령>", required=True)

    monthly = report.add_parser("monthly", help="월간 수불")
    monthly.add_argument("month", help="YYYY-MM")
    formatting.add_json_flag(monthly)
    monthly.set_defaults(run=monthly_report)

    daily = report.add_parser("daily", help="일간 수불")
    daily.add_argument("day", nargs="?", help="YYYY-MM-DD. 없으면 오늘")
    formatting.add_json_flag(daily)
    daily.set_defaults(run=daily_report)

    low = report.add_parser("low", help="재고가 부족한 품목")
    formatting.add_json_flag(low)
    low.set_defaults(run=low_report)

    value = report.add_parser("value", help="재고 금액")
    formatting.add_json_flag(value)
    value.set_defaults(run=value_report)

    expiring = report.add_parser("expiring", help="유통기한이 가까운 로트")
    expiring.add_argument("--days", type=int, help="며칠 안에 오는 것까지 볼지. 없으면 설정값")
    expiring.add_argument("--today", help="기준 날짜 (YYYY-MM-DD). 없으면 오늘")
    formatting.add_json_flag(expiring)
    expiring.set_defaults(run=expiring_report)


def _period_table(rows):
    table = [
        [row["sku"], row["name"], formatting.qty(row["opening"]), formatting.qty(row["in"]), formatting.qty(row["out"]), formatting.signed(row["adjust"]), formatting.qty(row["closing"])]
        for row in rows
    ]
    formatting.emit_table(PERIOD_HEADERS, table, empty="기록이 없다")
    if rows:
        totals = reports.totals(rows)
        print(f"합계  입고 {formatting.qty(totals['in'])}  출고 {formatting.qty(totals['out'])}  조정 {formatting.signed(totals['adjust'])}")


def monthly_report(conn, args, config):
    year, month = timeutil.parse_month(args.month)
    rows = reports.monthly_summary(conn, year, month)
    if args.json:
        return formatting.emit_json({"month": f"{year:04d}-{month:02d}", "rows": rows, "totals": reports.totals(rows)})
    print(f"{year}년 {month}월 수불")
    _period_table(rows)


def daily_report(conn, args, config):
    day = timeutil.parse_day(args.day) if args.day else timeutil.today()
    rows = reports.daily_summary(conn, day)
    if args.json:
        return formatting.emit_json({"day": day.isoformat(), "rows": rows, "totals": reports.totals(rows)})
    print(f"{day.isoformat()} 수불")
    _period_table(rows)


def low_report(conn, args, config):
    rows = alerts.low_stock(conn)
    if args.json:
        return formatting.emit_json(rows)
    table = [[row["sku"], row["name"], formatting.qty(row["stock"]), formatting.qty(row["reorder_point"]), formatting.qty(row["shortage"])] for row in rows]
    formatting.emit_table(["SKU", "이름", "재고", "재주문졈", "부족"], table, empty="부족한 품목이 없다")


def value_report(conn, args, config):
    lines, total = reports.stock_value(conn)
    if args.json:
        return formatting.emit_json({"lines": lines, "total": total, "by_family": valuation.share_by_family(lines)})
    table = [[line["sku"], line["name"], formatting.qty(line["qty"]), formatting.won(line["unit_cost"]), formatting.won(line["amount"])] for line in lines]
    formatting.emit_table(["SKU", "이름", "재고", "단가", "금액"], table, empty="재고가 없다")
    print(f"합계  {formatting.won(total)}")


def expiring_report(conn, args, config):
    days = config.expiry_warn_days if args.days is None else args.days
    today = timeutil.parse_day(args.today) if args.today else None
    rows = alerts.expiring_lots(conn, today, days)
    if args.json:
        return formatting.emit_json(rows)
    table = [[row["sku"], row["name"], row["lot_no"], formatting.qty(row["qty"]), row["expires_on"], row["days_left"]] for row in rows]
    formatting.emit_table(["SKU", "이름", "로트", "수량", "유통기한", "남은 날"], table, empty="임박한 로트가 없다")
