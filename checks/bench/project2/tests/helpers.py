"""테스트가 함께 쓰는 것들."""
import contextlib
import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from darak import bookings, clock, coupons, members, rooms
from darak.cli import main
from darak.models import POSTPAID
from darak.store import Store


class StoreCase(unittest.TestCase):
    """임시 폴더의 자료 파일 하나와, 고정한 지금 시각으로 돈다."""

    NOW = "2026-12-01 09:00"

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "darak.json"
        self.at(self.NOW)
        self.store = Store(self.path)

    def at(self, text):
        """지금 시각을 바꾼다."""
        patch = mock.patch.dict(os.environ, {"DARAK_NOW": text, "DARAK_DATA": str(self.path)})
        patch.start()
        self.addCleanup(patch.stop)

    def basics(self):
        """방 둘, 선불 회원 하나, 후불 회원 하나."""
        rooms.add(self.store, "A", "회의실 A", 20000, 8)
        rooms.add(self.store, "B", "스터디룸 B", 12000)
        members.add(self.store, "kim", "김하늘", "010-2345-6789")
        members.add(self.store, "corp", "한빛", "010-9876-5432", POSTPAID)
        return self.store

    def book(self, room="A", member="kim", start="2026-12-03 10:00", end="11:00", coupon=None):
        begin = clock.parse(start)
        return bookings.create(self.store, room, member, begin, clock.resolve_end(begin, end), coupon)

    def coupon(self, code="GIFT", kind="amount", value=3000, expires=None):
        return coupons.add(self.store, code, kind, value, expires)

    def cli(self, *argv):
        """명령을 돌리고 (종료 코드, 표준 출력, 표준 오류)를 돌려준다. 자료는 파일에서 다시 읽는다."""
        self.store.save()
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = main(["--data", str(self.path), *argv])
            except SystemExit as exit_:
                code = exit_.code
        self.store = Store(self.path)
        return code, out.getvalue(), err.getvalue()
