"""HTTP API.

handle()이 요청 하나를 처리한다. 서버 없이도 부를 수 있어서 테스트와 다른 도구가 그대로 쓴다.
serve()는 표준 라이브러리의 http.server로 handle()을 감싼다.
"""
import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, urlsplit

from gogan.api import handlers_items, handlers_reports, handlers_stock
from gogan.domain.errors import GoganError
from gogan.storage import db
from gogan.util import log

logger = log.get("api")

# (메서드, 경로 모양, 처리 함수). 경로의 <이름>은 처리 함수의 인자로 넘어간다.
ROUTES = [
    ("GET", "/api/health", lambda conn, query, body: (200, {"ok": True})),
    ("GET", "/api/items", handlers_items.list_items),
    ("POST", "/api/items", handlers_items.create_item),
    ("GET", "/api/items/<sku>", handlers_items.get_item),
    ("PATCH", "/api/items/<sku>", handlers_items.update_item),
    ("GET", "/api/stock", handlers_stock.list_stock),
    ("GET", "/api/stock/<sku>", handlers_stock.get_stock),
    ("GET", "/api/movements", handlers_stock.list_movements),
    ("POST", "/api/movements", handlers_stock.create_movement),
    ("GET", "/api/reports/monthly", handlers_reports.monthly),
    ("GET", "/api/reports/low", handlers_reports.low),
    ("GET", "/api/reports/reorder", handlers_reports.reorder),
    ("GET", "/api/reports/expiring", handlers_reports.expiring),
]


def _compile(shape):
    return re.compile("^" + re.sub(r"<(\w+)>", r"(?P<\1>[^/]+)", shape) + "/?$")


COMPILED = [(method, _compile(shape), handler) for method, shape, handler in ROUTES]


def handle(conn, method, path, query=None, body=None):
    """요청 하나를 처리해 (상태 코드, 내용)을 돌려준다. 내용은 JSON으로 바꿀 수 있는 값이다."""
    query = query or {}
    allowed = False
    for route_method, pattern, handler in COMPILED:
        found = pattern.match(path)
        if not found:
            continue
        allowed = True
        if route_method != method.upper():
            continue
        try:
            return handler(conn, query, body, **found.groupdict())
        except GoganError as error:
            return error.status, {"error": str(error)}
        except (ValueError, TypeError) as error:
            return 400, {"error": str(error)}
        except Exception:  # 처리 함수의 버그. 서버는 죽지 않는다
            logger.exception("처리 중 오류: %s %s", method, path)
            return 500, {"error": "서버 오류"}
    if allowed:
        return 405, {"error": "허용하지 않는 메서드다"}
    return 404, {"error": "없는 경로다"}


def make_handler(db_path, token=""):
    """요청마다 연결을 새로 여는 처리기 클래스를 만든다."""

    class Handler(BaseHTTPRequestHandler):
        def _respond(self, status, payload):
            data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _dispatch(self):
            if token and self.headers.get("Authorization") != f"Bearer {token}":
                return self._respond(401, {"error": "토큰이 맞지 않는다"})
            parts = urlsplit(self.path)
            body = None
            length = int(self.headers.get("Content-Length") or 0)
            if length:
                try:
                    body = json.loads(self.rfile.read(length).decode("utf-8"))
                except ValueError:
                    return self._respond(400, {"error": "JSON이 아니다"})
            conn = db.open_db(db_path)
            try:
                status, payload = handle(conn, self.command, parts.path, dict(parse_qsl(parts.query)), body)
            finally:
                conn.close()
            self._respond(status, payload)

        do_GET = do_POST = do_PATCH = _dispatch

        def log_message(self, format, *args):
            logger.info("%s %s", self.address_string(), format % args)

    return Handler


def serve(config):
    """서버를 띄운다. Ctrl+C로 끈다."""
    server = ThreadingHTTPServer((config.host, config.port), make_handler(config.db_path, config.api_token))
    logger.info("듣는 곳: http://%s:%s", config.host, config.port)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
