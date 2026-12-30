"""주기 작업과 서버 명령."""
from gogan.api import app
from gogan.cli import formatting
from gogan.jobs import daily_snapshot, expiry_job, reorder_job, scheduler
from gogan.storage import db
from gogan.util import config as config_module
from gogan.util import log, timeutil

JOB_NAMES = ("snapshot", "reorder", "expiry")


def register(groups):
    job = groups.add_parser("job", help="주기 작업").add_subparsers(dest="command", metavar="<명령>", required=True)

    run = job.add_parser("run", help="작업 하나를 지금 돌린다")
    run.add_argument("name", choices=JOB_NAMES)
    run.add_argument("--date", help="기준 날짜 (YYYY-MM-DD). snapshot은 그날의 마감 재고를 적는다. 없으면 어제")
    run.add_argument("--apply", action="store_true", help="reorder: 제안만 하지 않고 발주서까지 만든다")
    formatting.add_json_flag(run)
    run.set_defaults(run=run_job)

    loop = job.add_parser("loop", help="정해진 간격으로 계속 돌린다")
    loop.add_argument("--once", action="store_true", help="지금 돌 차례인 것만 돌리고 끝낸다")
    loop.set_defaults(run=run_loop)

    serve = groups.add_parser("serve", help="API 서버를 띄운다")
    serve.add_argument("--host")
    serve.add_argument("--port", type=int)
    serve.set_defaults(run=run_server)


def run_job(conn, args, config):
    day = timeutil.parse_day(args.date) if args.date else None
    if args.name == "snapshot":
        day, count = daily_snapshot.run(conn, day)
        if args.json:
            return formatting.emit_json({"day": day.isoformat(), "items": count})
        print(f"{day.isoformat()} 마감 재고를 적었다 ({count}품목)")
    elif args.name == "reorder":
        result = reorder_job.run(conn, dry_run=not args.apply)
        if args.json:
            return formatting.emit_json(result)
        for line in reorder_job.format_lines(result["suggestions"]):
            print(line)
        if not result["suggestions"]:
            print("발주할 품목이 없다")
        if result["orders"]:
            print(f"발주서 {len(result['orders'])}건을 만들었다: {', '.join(str(number) for number in result['orders'])}")
    else:
        rows, path = expiry_job.run(conn, config, today=day)
        if args.json:
            return formatting.emit_json({"lots": rows, "file": str(path) if path else None})
        print(f"유통기한 임박 {len(rows)}건" + (f" → {path}" if path else ""))


def run_loop(conn, args, config):
    log.setup()
    schedule = scheduler.Scheduler(scheduler.default_jobs(config), scheduler.state_path(config))
    if args.once:
        for name, summary in schedule.run_pending(conn, config):
            print(f"{name}: {summary}")
        return 0
    conn.close()
    schedule.loop(lambda: db.open_db(config.db_path), config)


def run_server(conn, args, config):
    log.setup()
    conn.close()
    app.serve(config_module.with_overrides(config, host=args.host, port=args.port))
