"""명령줄 진입점.

    python -m gogan [--db 파일] [--config 파일] <묶음> <명령> ...

종료 코드: 0은 성공, 1은 처리하다 난 오류(없는 품목, 재고 부족 등), 2는 잘못된 사용법이다.
"""
import argparse
import sys

from gogan import __version__
from gogan.cli import commands_data, commands_items, commands_jobs, commands_po, commands_report, commands_stock
from gogan.domain.errors import GoganError
from gogan.storage import db
from gogan.util import config as config_module


def build_parser():
    parser = argparse.ArgumentParser(prog="gogan", description="곳간: 작은 가게를 위한 재고 관리 도구")
    parser.add_argument("--version", action="version", version=f"gogan {__version__}")
    parser.add_argument("--db", help="DB 파일. 없으면 설정 파일의 값(기본 var/gogan.db)")
    parser.add_argument("--config", help="설정 파일. 없으면 지금 폴더의 gogan.toml")
    groups = parser.add_subparsers(dest="group", metavar="<묶음>", required=True)
    for module in (commands_items, commands_stock, commands_report, commands_data, commands_po, commands_jobs):
        module.register(groups)
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        config = config_module.with_overrides(config_module.load(args.config), db_path=args.db)
    except (OSError, ValueError) as error:
        print(f"오류: {error}", file=sys.stderr)
        return 2
    conn = db.open_db(config.db_path)
    try:
        return args.run(conn, args, config) or 0
    except GoganError as error:
        print(f"오류: {error}", file=sys.stderr)
        return 1
    except (ValueError, OSError) as error:
        print(f"오류: {error}", file=sys.stderr)
        return 1
    finally:
        conn.close()


if __name__ == "__main__":
    sys.exit(main())
