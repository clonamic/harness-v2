"""HTTP 처리. WSGI 앱 하나다. `python -m darak serve`가 wsgiref로 띄운다.

자료 파일은 DARAK_DATA나 설정의 경로를 쓴다. 응답은 모두 JSON이다.
오류는 {"error": 글}로 준다: 잘못된 요청 400, 없는 것 404, 지금 상태로 할 수 없는 일 409.
"""
import json
import re
from http import HTTPStatus
from urllib.parse import parse_qs

from darak import bookings, clock, policy, pricing, reports, rooms, settings
from darak.models import BOOKED
from darak.store import NotFound, Store, opened

ROUTES = []


def route(method, pattern):
    def register(handler):
        ROUTES.append((method, re.compile(pattern + "$"), handler))
        return handler

    return register


class Request:
    def __init__(self, environ):
        self.method = environ.get("REQUEST_METHOD", "GET").upper()
        self.path = environ.get("PATH_INFO") or "/"
        self.query = {key: values[0] for key, values in parse_qs(environ.get("QUERY_STRING", "")).items()}
        size = int(environ.get("CONTENT_LENGTH") or 0)
        raw = environ["wsgi.input"].read(size) if size else b""
        try:
            self.body = json.loads(raw) if raw else {}
        except ValueError:
            raise ValueError("본문이 JSON이 아니다") from None

    def need(self, *names):
        missing = [name for name in names if not self.query.get(name) and not self.body.get(name)]
        if missing:
            raise ValueError(f"빠진 값: {', '.join(missing)}")
        return [self.query.get(name) or self.body.get(name) for name in names]


def _data():
    return settings.data_path()


def app(environ, start_response):
    try:
        request = Request(environ)
        status, payload = dispatch(request)
    except NotFound as error:
        status, payload = 404, {"error": str(error)}
    except bookings.BookingError as error:
        status, payload = 409, {"error": str(error)}
    except ValueError as error:
        status, payload = 400, {"error": str(error)}
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    start_response(f"{status} {HTTPStatus(status).phrase}", [("Content-Type", "application/json; charset=utf-8"), ("Content-Length", str(len(body)))])
    return [body]


def dispatch(request):
    allowed = []
    for method, pattern, handler in ROUTES:
        found = pattern.match(request.path)
        if found:
            if method == request.method:
                return handler(request, **found.groupdict())
            allowed.append(method)
    if allowed:
        return 405, {"error": f"{request.method}는 받지 않는다 ({', '.join(allowed)})"}
    return 404, {"error": f"없는 경로다: {request.path}"}


@route("GET", r"/rooms")
def list_rooms(request):
    return 200, [room.to_dict() for room in rooms.listing(Store(_data()))]


@route("GET", r"/quote")
def quote(request):
    """GET /quote?room=A&start=2026-12-14 10:00&end=11:30"""
    room_id, start, end = request.need("room", "start", "end")
    start = clock.parse(start)
    return 200, pricing.quote(rooms.get(Store(_data()), room_id), start, clock.resolve_end(start, end))


@route("POST", r"/bookings")
def create_booking(request):
    room_id, member_id, start, end = request.need("room", "member", "start", "end")
    start = clock.parse(start)
    with opened(_data()) as store:
        booking = bookings.create(store, room_id, member_id, start, clock.resolve_end(start, end), request.body.get("coupon"))
    return 201, booking.to_dict()


@route("GET", r"/bookings/(?P<booking_id>\d+)")
def show_booking(request, booking_id):
    return 200, bookings.get(Store(_data()), int(booking_id)).to_dict()


@route("POST", r"/bookings/(?P<booking_id>\d+)/cancel")
def cancel_booking(request, booking_id):
    with opened(_data()) as store:
        return 200, bookings.cancel(store, int(booking_id))


@route("GET", r"/bookings/(?P<booking_id>\d+)/cancel-quote")
def cancel_quote(request, booking_id):
    """지금 취소하면 수수료와 환불이 얼마인지. 아무것도 바꾸지 않는다."""
    booking = bookings.get(Store(_data()), int(booking_id))
    if booking.status != BOOKED:
        return 409, {"error": f"{booking.id}번 예약은 취소할 수 없다 (상태: {booking.status})"}
    rate = policy.fee_rate(booking, clock.now())
    fee = booking.paid * rate // 100
    return 200, {"booking": booking.id, "rate": rate, "fee": fee, "refund": booking.paid - fee}


@route("GET", r"/reports/usage")
def usage(request):
    (month,) = request.need("month")
    return 200, reports.usage(Store(_data()), month)


def serve(host, port):
    from wsgiref.simple_server import make_server

    with make_server(host, port, app) as server:
        print(f"http://{host}:{port} 에서 듣는다. 멈추려면 Ctrl+C")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
