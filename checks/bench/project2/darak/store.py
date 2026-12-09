"""JSON 파일 하나에 모든 자료를 담는다.

읽을 때 파일 전체를 읽고, 저장할 때 옆에 임시 파일을 쓴 뒤 바꿔 끼운다.
한 지점에서 한 사람이 쓰는 도구라 잠금은 두지 않는다.
"""
import json
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path

from darak.models import Booking, Coupon, Entry, Invoice, Member, Room

VERSION = 2
KINDS = {"rooms": Room, "members": Member, "coupons": Coupon, "bookings": Booking, "ledger": Entry, "invoices": Invoice}


class NotFound(LookupError):
    pass


def _key(kind):
    return "code" if kind == "coupons" else "id"


class Store:
    def __init__(self, path):
        self.path = Path(path)
        self.data = self._read()

    def _read(self):
        if not self.path.is_file():
            return {"version": VERSION, **{name: [] for name in KINDS}}
        return migrate(json.loads(self.path.read_text(encoding="utf-8")))

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        handle, temporary = tempfile.mkstemp(dir=self.path.parent, prefix=".darak-", suffix=".json")
        with os.fdopen(handle, "w", encoding="utf-8") as out:
            json.dump(self.data, out, ensure_ascii=False, indent=1)
        os.replace(temporary, self.path)

    def all(self, kind):
        return [KINDS[kind].from_dict(row) for row in self.data[kind]]

    def get(self, kind, key):
        for row in self.data[kind]:
            if row[_key(kind)] == key:
                return KINDS[kind].from_dict(row)
        raise NotFound(f"{kind}에 {key}가 없다")

    def put(self, kind, record):
        """같은 키가 있으면 바꿔 끼우고 없으면 더한다."""
        row = record.to_dict()
        rows = self.data[kind]
        for index, old in enumerate(rows):
            if old[_key(kind)] == row[_key(kind)]:
                rows[index] = row
                return record
        rows.append(row)
        return record

    def remove(self, kind, key):
        self.data[kind] = [row for row in self.data[kind] if row[_key(kind)] != key]

    def next_id(self, kind):
        return max((row["id"] for row in self.data[kind]), default=0) + 1


def migrate(raw):
    """옛 파일을 지금 꼴로 올린다. 버전 1에는 쿠폰과 청구서가 없었다."""
    if raw.get("version", 1) < 2:
        for row in raw.get("bookings", []):
            row.setdefault("discount", 0)
            row.setdefault("coupon", None)
    for name in KINDS:
        raw.setdefault(name, [])
    raw["version"] = VERSION
    return raw


@contextmanager
def opened(path):
    """바꾸는 일 한 묶음. 오류 없이 끝나면 저장하고, 오류가 나면 아무것도 저장하지 않는다."""
    store = Store(path)
    yield store
    store.save()
