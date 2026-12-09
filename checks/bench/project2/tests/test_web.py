import io
import json
from wsgiref.util import setup_testing_defaults

from darak import web

from tests.helpers import StoreCase


def call(method, path, query="", body=None):
    raw = json.dumps(body).encode("utf-8") if body is not None else b""
    environ = {"REQUEST_METHOD": method, "PATH_INFO": path, "QUERY_STRING": query, "CONTENT_LENGTH": str(len(raw)), "wsgi.input": io.BytesIO(raw)}
    setup_testing_defaults(environ)
    seen = {}
    body = b"".join(web.app(environ, lambda status, headers: seen.setdefault("status", status)))
    return int(seen["status"].split()[0]), json.loads(body)


class WebTest(StoreCase):
    def setUp(self):
        super().setUp()
        self.basics()
        self.store.save()

    def test_rooms(self):
        status, payload = call("GET", "/rooms")
        self.assertEqual((status, [room["id"] for room in payload]), (200, ["A", "B"]))

    def test_quote_an_hour(self):
        status, payload = call("GET", "/quote", "room=A&start=2026-12-03+10:00&end=11:00")
        self.assertEqual((status, payload["price"], payload["slots"]), (200, 20000, 2))

    def test_quote_needs_room(self):
        status, payload = call("GET", "/quote", "start=2026-12-03+10:00&end=11:00")
        self.assertEqual(status, 400)
        self.assertIn("room", payload["error"])

    def test_book_and_show(self):
        status, payload = call("POST", "/bookings", body={"room": "B", "member": "kim", "start": "2026-12-03 10:00", "end": "12:00"})
        self.assertEqual((status, payload["paid"]), (201, 24000))
        status, payload = call("GET", f"/bookings/{payload['id']}")
        self.assertEqual((status, payload["room"]), (200, "B"))

    def test_overlap_is_conflict(self):
        call("POST", "/bookings", body={"room": "B", "member": "kim", "start": "2026-12-03 10:00", "end": "12:00"})
        status, _ = call("POST", "/bookings", body={"room": "B", "member": "kim", "start": "2026-12-03 11:00", "end": "12:00"})
        self.assertEqual(status, 409)

    def test_cancel(self):
        _, booked = call("POST", "/bookings", body={"room": "A", "member": "kim", "start": "2026-12-03 10:00", "end": "11:00"})
        status, payload = call("POST", f"/bookings/{booked['id']}/cancel")
        self.assertEqual((status, payload["refund"]), (200, 20000))

    def test_unknown_booking(self):
        self.assertEqual(call("GET", "/bookings/99")[0], 404)

    def test_wrong_method(self):
        self.assertEqual(call("DELETE", "/rooms")[0], 405)
