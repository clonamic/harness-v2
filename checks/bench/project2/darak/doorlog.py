"""출입 기록 가져오기. 출입문 단말이 내보낸 CSV로 후불 예약을 체크아웃 처리한다.

파일 꼴은 `room,member,date,out`이다(예: `A,hanbit,2026-12-15,14:10`). 같은 방, 같은 회원이 그날 잡은 예약 가운데
나간 시각 전에 시작한, 아직 체크아웃하지 않은 마지막 예약을 체크아웃한다. 맞는 예약이 없는 줄은 건너뛰고 알린다.
월말 정산(settle)이 이 시각까지 쓴 시간으로 청구한다.
"""
import csv
from datetime import timedelta

from darak import bookings, clock
from darak.models import BOOKED

# 단말은 나간 시각의 초를 버리고 적는다. 마지막 30분이 청구에서 빠지지 않게 29분을 얹어 적는다
CARRY = timedelta(minutes=29)


def _match(store, room, member, out):
    found = [
        booking
        for booking in store.all("bookings")
        if booking.status == BOOKED and booking.room == room and booking.member == member and booking.start[:10] == f"{out:%Y-%m-%d}" and clock.parse(booking.start) < out
    ]
    return max(found, key=lambda booking: booking.start) if found else None


def import_file(store, path):
    """(체크아웃한 예약 번호들, 건너뛴 줄 [(줄 번호, 까닭)])."""
    done, skipped = [], []
    with open(path, encoding="utf-8-sig", newline="") as handle:
        for number, row in enumerate(csv.DictReader(handle), start=2):
            try:
                out = clock.parse(f"{row['date'].strip()} {row['out'].strip()}")
            except (KeyError, AttributeError, ValueError):
                skipped.append((number, "날짜나 시각을 읽지 못했다"))
                continue
            booking = _match(store, (row.get("room") or "").strip().upper(), (row.get("member") or "").strip().lower(), out)
            if booking is None:
                skipped.append((number, "맞는 예약이 없다"))
                continue
            bookings.checkout(store, booking.id, out + CARRY)
            done.append(booking.id)
    return done, skipped
