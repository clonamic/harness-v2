"""테스트가 함께 쓰는 것들."""
import contextlib
import io

from gogan.cli.main import main
from gogan.domain.models import Item, Supplier
from gogan.storage import db
from gogan.storage.items_repo import ItemsRepo
from gogan.storage.suppliers_repo import SuppliersRepo
from gogan.util import timeutil


def memory_db():
    """스키마를 올린 메모리 DB."""
    return db.open_db()


def add_item(conn, sku="A-1", name="시험 품목", **fields):
    return ItemsRepo(conn).add(Item(sku=sku, name=name, **fields))


def add_supplier(conn, name="시험 공급처", lead_days=3):
    return SuppliersRepo(conn).add(Supplier(name=name, lead_days=lead_days))


def kst(text):
    """ "2026-11-03 14:00"을 KST 시각으로."""
    return timeutil.parse_local(text)


def run_cli(db_path, *argv):
    """명령을 돌리고 (종료 코드, 표준 출력, 표준 오류)를 돌려준다."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = main(["--db", str(db_path), *argv])
        except SystemExit as exit_:
            code = exit_.code
    return code, out.getvalue(), err.getvalue()
