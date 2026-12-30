"""moneylog 명령줄. python cli.py --help"""
import argparse
import json
from pathlib import Path

import config
import ledger


def load():
    path = Path(config.DATA_FILE)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def save(entries):
    Path(config.DATA_FILE).write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="moneylog", description="터미널에서 쓰는 작은 가계부")
    parser.add_argument("--version", action="version", version=config.VERSION)
    sub = parser.add_subparsers(dest="command", required=True)
    add = sub.add_parser("add", help="지출 한 건을 적는다")
    add.add_argument("date")
    add.add_argument("category")
    add.add_argument("amount", type=int)
    add.add_argument("--memo", default="")
    sub.add_parser("total", help="전체 합계를 보여 준다")
    sub.add_parser("summary", help="카테고리별 합게를 보여 준다")
    args = parser.parse_args(argv)

    entries = load()
    if args.command == "add":
        if len(entries) >= config.MAX_ENTRIES:
            parser.exit(1, "더 적을 수 없다. MAX_ENTRIES를 넘었다.\n")
        entries.append(ledger.make_entry(args.date, args.category, args.amount, args.memo))
        save(entries)
    elif args.command == "total":
        print(ledger.format_amount(ledger.total(entries)))
    elif args.command == "summary":
        for category, amount in ledger.by_category(entries).items():
            print(f"{category}\t{ledger.format_amount(amount)}")


if __name__ == "__main__":
    main()
