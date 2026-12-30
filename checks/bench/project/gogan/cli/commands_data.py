"""DB 만들기, CSV 가져오기와 내보내기."""
import sys

from gogan.cli import formatting
from gogan.services import exporter, importer
from gogan.storage import db, migrations
from gogan.util import timeutil


def register(groups):
    groups.add_parser("init", help="DB 파일을 만들거나 최신 스키마로 올린다").set_defaults(run=init_db)

    importing = groups.add_parser("import", help="CSV 가져오기").add_subparsers(dest="command", metavar="<무엇>", required=True)
    for name, text, run in (("items", "품목 CSV", import_items), ("movements", "입출고 CSV", import_movements), ("orders", "주문 CSV. 주문마다 통째로 출고한다", import_orders)):
        command = importing.add_parser(name, help=text)
        command.add_argument("file")
        formatting.add_json_flag(command)
        command.set_defaults(run=run)

    exporting = groups.add_parser("export", help="CSV 내보내기").add_subparsers(dest="command", metavar="<무엇>", required=True)
    items = exporting.add_parser("items", help="품목과 지금 재고")
    items.add_argument("file")
    items.set_defaults(run=export_items)
    movements = exporting.add_parser("movements", help="입출고 기록")
    movements.add_argument("file")
    movements.add_argument("--from", dest="start", help="이 날부터 (YYYY-MM-DD)")
    movements.add_argument("--to", dest="end", help="이 날까지 (YYYY-MM-DD)")
    movements.set_defaults(run=export_movements)


def init_db(conn, args, config):
    # main()이 연결을 열면서 이미 스키마를 올렸다. 여기서는 결과만 알린다.
    print(f"DB: {config.db_path} (스키마 버전 {migrations.current_version(conn)}, 표 {len(db.table_names(conn))}개)")


def _report_import(result, args, what):
    if args.json:
        formatting.emit_json(result.as_dict())
    else:
        print(f"{what}: 새로 {result.created}건, 고침 {result.updated}건, 건너뜀 {result.skipped}건")
        for line, reason in result.errors:
            print(f"  {line}번째 줄: {reason}", file=sys.stderr)
    return 1 if result.errors and not (result.created or result.updated) else 0


def import_items(conn, args, config):
    return _report_import(importer.import_items(conn, args.file), args, "품목")


def import_movements(conn, args, config):
    return _report_import(importer.import_movements(conn, args.file), args, "입출고")


def import_orders(conn, args, config):
    return _report_import(importer.import_orders(conn, args.file), args, "주문 출고")


def export_items(conn, args, config):
    count = exporter.export_items(conn, args.file)
    print(f"품목 {count}건을 썼다: {args.file}")


def export_movements(conn, args, config):
    start = timeutil.parse_day(args.start) if args.start else None
    end = timeutil.parse_day(args.end) if args.end else None
    count = exporter.export_movements(conn, args.file, start, end)
    print(f"입출고 {count}건을 썼다: {args.file}")
