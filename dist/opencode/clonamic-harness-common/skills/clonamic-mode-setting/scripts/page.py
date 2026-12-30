"""설정 화면. 이 컴퓨터에서만 열리는 작은 서버를 뒤에 띄우고 주소를 알려 준다.

    python3 -I scripts/page.py [--models 이름,이름] [--text] [--no-browser] [--port 47800] [--idle 1800]

- 이 명령은 주소를 찍고 바로 끝난다. 서버는 뒤에서 혼자 돈다.
- 127.0.0.1에만 열린다. 포트는 47800에서 시작하고, 쓰는 중이면 1씩 올려 스무 개까지 본다.
  남이 쓰는 포트를 같이 쓰지 않으려고 주소 다시 쓰기를 켜지 않았다. 그래서 방금 꺼진 서버의 포트는 30초쯤 쓰는 중으로 보인다.
- 주소에 든 일회용 토큰이 요청마다 있어야 한다. Host 머리말이 다르면 받지 않는다. 다른 출처의 요청을 허락하는 머리말은 보내지 않는다.
- 저장하면, 탭을 닫으면, --idle 초 동안 요청이 없으면 꺼진다.
- 화면을 띄울 수 없는 곳(원격 접속, 화면이 없는 서버)이거나 --text면 서버를 띄우지 않고 모든 환경의 지금 매핑을 글로 찍는다.
- --models는 부르는 쪽이 이 환경에서 본 모델 이름이다. 모델 목록을 알려 주는 명령이 없는 환경은 이것으로 새 이름을 안다.

설정을 읽고, 따지고, 풀고, 쓰는 일은 등급 스킬의 settings.py가 한다. 화면은 서버가 풀어 준 것을 그리기만 한다.

환경마다 다른 것은 꾸러미의 hosts.json에서 읽는다. 환경이 늘어도 이 파일은 그대로다.
    detect.command       이 이름의 실행 파일이 있으면 그 환경이 이 컴퓨터에 있다고 본다.
    list-models.command  모델 이름을 찍는 명령. 낱말의 목록으로 적는다.
    list-models.pattern  그 출력에서 이름을 읽는 정규식. 묶음이 하나 있으면 묶음을, 없으면 맞은 글 전체를 이름으로 읽는다.
전에 본 모델 이름은 <하네스 집>/harness/models.json에 적어 둔다. 거기 없던 이름이 "새로 보이는" 이름이다.
"""
import argparse
import hmac
import json
import os
import re
import secrets
import shutil
import socketserver
import subprocess
import sys
import time
import webbrowser
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

ME = Path(__file__).resolve()
HERE = ME.parent
sys.dont_write_bytecode = True  # 꾸러미 폴더에 __pycache__를 남기지 않는다
sys.path.insert(0, str(HERE.parents[1] / "clonamic-harness-grades" / "scripts"))
import settings  # noqa: E402

SEEN = settings.HOME / "harness" / "models.json"  # 환경 → 전에 본 모델 이름
PORTS = 20  # 첫 포트부터 이만큼 본다
GRACE = 2  # 탭이 닫혔다는 신호 뒤에 기다리는 초. 새로 고침이면 그 안에 다음 요청이 온다
HEADERS = {
    "Cache-Control": "no-store",
    "Referrer-Policy": "no-referrer",
    "X-Content-Type-Options": "nosniff",
    # 화면은 자기 안의 글과 이 서버만 쓴다. 밖의 것은 브라우저가 막는다.
    "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:; connect-src 'self'; base-uri 'none'; form-action 'none'",
}
TEXT_ONLY = "화면을 띄울 수 없는 곳이라 글로 보여 준다. 바꿀 것은 말로 시키면 된다."
OPENED = "저장하거나 탭을 닫으면 꺼진다. {minutes:g}분 동안 쓰지 않아도 꺼진다."


def names(values):
    """모델 이름으로 쓸 수 있는 것만, 처음 나온 순서로."""
    return list(dict.fromkeys(value.strip() for value in values if settings.is_name(value)))


def listed(facts):
    """그 환경의 명령으로 모델 이름을 찾는다. 명령이 없거나 실패하면 빈 목록이다."""
    how = facts.get("list-models")
    if not how:
        return []
    try:
        found = subprocess.run(how["command"], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=15)
    except (OSError, subprocess.SubprocessError):
        return []
    return re.findall(how["pattern"], found.stdout, re.M)


def discover(extra, new, refresh_efforts=False):
    """환경마다 이 컴퓨터에 있는지와 아는 모델 이름, 필요 시 동적 허용 강도를 찾는다.

    아는 이름은 기본값, 저장한 값, 전에 본 이름, 이번에 찾은 이름이다.
    전에 보지 못한 이름은 new에 모아 이 서버가 도는 동안 표시하고, 다음을 위해 적어 둔다.
    refresh_efforts가 참이면 list-efforts가 있는 환경의 모델별 허용 강도도 조회해 efforts.json에 적어 둔다.
    """
    if refresh_efforts:
        settings.refresh_efforts()
    try:
        seen = {host: names(found) for host, found in json.loads(SEEN.read_bytes()).items() if isinstance(found, list)}
    except (OSError, ValueError, AttributeError):
        seen = {}
    saved = settings.load()[0]["models"]
    hosts, now = {}, {}
    for host, facts in settings.HOSTS.items():
        here = bool(shutil.which(facts.get("detect", {}).get("command", "")))
        found = names((listed(facts) if here else []) + (extra if host == settings.THIS else []))
        before = names([*facts["models"].values(), *saved.get(host, {}).values(), *seen.get(host, [])])
        new[host] = names(new.get(host, []) + [name for name in found if name not in before])
        now[host] = names(seen.get(host, []) + found)
        hosts[host] = {
            "here": here,
            "lists": "list-models" in facts,
            "models": facts["models"],
            "known": names(before + found),
            "new": new[host],
        }
    if now != seen and any(now.values()):
        settings.write(SEEN, now)
    return hosts


def resolve(draft):
    """화면이 보낸 설정을 따지고 풀어 준다. text는 이대로 저장했을 때 나올 지금 매핑이다."""
    chosen, notes = settings.valid(draft)
    grade = chosen.get("grade", settings.TABLE["default"])
    return {
        "settings": chosen,
        "notes": notes,
        "grades": {name: list(settings.rows(chosen, name)) for name in settings.GRADES},
        "rows": {host: list(settings.rows(chosen, grade, host)) for host in settings.HOSTS},
        "text": settings.mapping(loaded=(chosen, notes, "")),
    }


class Page(BaseHTTPRequestHandler):
    timeout = 5  # 멈춘 연결 하나가 서버를 붙잡지 못하게 한다

    def log_message(self, *args):  # 뒤에서 도는 서버라 찍을 곳이 없다
        pass

    def reply(self, code, body, kind="application/json"):
        if not isinstance(body, bytes):
            body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        for name, value in {"Content-Type": f"{kind}; charset=utf-8", "Content-Length": str(len(body)), **HEADERS}.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def draft(self):
        """요청 본문에 든 설정. 여기서는 모양만 본다. 값을 따지는 일은 settings.valid가 한다."""
        try:
            data = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)))
        except ValueError:
            data = None
        if not isinstance(data, dict):
            raise ValueError("설정은 JSON 객체로 보낸다")
        return data

    def route(self, routes):
        server, url = self.server, urlsplit(self.path)
        query = parse_qs(url.query)
        token = query.get("token", [""])[0]
        if self.headers.get("Host") != server.host or not hmac.compare_digest(token.encode(), server.token.encode()):
            return self.reply(403, {"error": "받지 않는 요청이다. 주소의 토큰이나 Host가 다르다"})
        if url.path not in routes:
            return self.reply(404, {"error": "없는 주소다"})
        self.refresh = query.get("refresh", [""])[0] == "1"
        server.deadline = time.monotonic() + server.idle
        try:
            routes[url.path]()
        except ValueError as error:
            self.reply(400, {"error": str(error)})
        except Exception as error:
            self.reply(500, {"error": f"서버에서 오류가 났다: {error}"})

    def do_GET(self):
        self.route({"/": self.page, "/state": self.state})

    def do_POST(self):
        self.route({"/preview": self.preview, "/save": self.save, "/bye": self.bye})

    def page(self):
        self.reply(200, (HERE / "page.html").read_bytes(), "text/html")

    def state(self):
        """화면을 처음 그릴 때와 "모델 다시 찾기"를 누를 때 부른다. refresh=1이면 허용 강도 캐시도 함께 갱신한다."""
        server = self.server
        loaded = settings.load()
        hosts = discover(server.extra, server.new, refresh_efforts=getattr(self, "refresh", False))
        self.reply(200, {
            "file": str(settings.FILE),
            "host": settings.THIS,
            "table": settings.TABLE,
            "hosts": hosts,
            "file_notes": loaded[1],
            **resolve(loaded[0]),
            "text": settings.mapping(loaded=loaded),  # 아직 고치지 않았으니 mapping.py가 지금 찍는 글 그대로다
        })

    def preview(self):
        self.reply(200, resolve(self.draft()))

    def save(self):
        # 화면은 등급, 칸, 모델 이름만 다룬다. 답과 시작 확인은 파일에 적힌 쓸 수 있는 값을 그대로 둔다.
        kept = {key: value for key, value in (settings.on_disk() or {}).items() if value in settings.CHOICES.get(key, ())}
        chosen, wrong = settings.valid({**self.draft(), **kept})
        if wrong:
            raise ValueError("저장하지 않았다. " + " / ".join(wrong))
        self.reply(200, {"done": settings.save(chosen)})
        self.server.deadline = 0

    def bye(self):
        self.reply(200, {})
        self.server.deadline = time.monotonic() + GRACE


def serve(args):
    """서버를 띄우고 주소 한 줄을 찍은 뒤, 꺼질 때까지 요청을 받는다."""
    for port in range(args.port, args.port + PORTS):
        try:
            server = socketserver.TCPServer(("127.0.0.1", port), Page)
            break
        except OSError:
            continue
    else:
        print(f"오류: 포트 {args.port}부터 {PORTS}개가 모두 쓰는 중이다", flush=True)
        return 1
    server.timeout = 0.5  # 이만큼마다 꺼질 때가 됐는지 본다
    server.host, server.token = f"127.0.0.1:{port}", secrets.token_urlsafe(24)
    server.idle, server.extra, server.new = args.idle, names(args.models.split(",")), {}
    address = f"http://{server.host}/?token={server.token}"
    print(address, flush=True)
    os.dup2(os.open(os.devnull, os.O_WRONLY), 1)  # 주소를 넘겼으니 부른 쪽의 출력에서 떨어진다
    if not args.no_browser:
        webbrowser.open(address)
    server.deadline = time.monotonic() + server.idle
    while time.monotonic() < server.deadline:
        server.handle_request()
    server.server_close()
    return 0


def screen():
    """화면을 띄울 수 있는 곳인가. 원격 접속이거나 화면이 없는 서버면 아니다."""
    if os.environ.get("SSH_CONNECTION") or os.environ.get("SSH_TTY"):
        return False
    return sys.platform in ("darwin", "win32") or bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="설정 화면을 띄우고 주소를 알려 준다.")
    parser.add_argument("--models", default="", help="이 환경에서 본 모델 이름. 쉼표로 나눈다")
    parser.add_argument("--text", action="store_true", help="화면을 띄우지 않고 지금 매핑을 글로 보여 준다")
    parser.add_argument("--no-browser", action="store_true", help="브라우저를 열지 않고 주소만 알려 준다")
    parser.add_argument("--port", type=int, default=47800, help="첫 포트. 쓰는 중이면 1씩 올린다")
    parser.add_argument("--idle", type=float, default=30 * 60, help="요청이 없을 때 꺼지기까지의 초")
    parser.add_argument("--serve", action="store_true", help=argparse.SUPPRESS)  # 뒤에서 도는 서버가 자기를 부를 때 쓴다
    args = parser.parse_args()
    if args.serve:
        return serve(args)
    if args.text or not screen():
        print(settings.everything() + "\n" + TEXT_ONLY)
        return 0
    # 서버는 새 세션에서 따로 돈다. 주소 한 줄만 받고 놓아 주므로 부른 쪽은 기다리지 않는다.
    server = subprocess.Popen(
        [sys.executable, "-I", str(ME), *sys.argv[1:], "--serve"],
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, start_new_session=True,
    )
    line = server.stdout.readline().decode("utf-8").strip()
    if not line.startswith("http://"):
        print(line or "오류: 설정 화면을 띄우지 못했다")
        return 1
    print(f"설정 화면: {line}\n" + OPENED.format(minutes=round(args.idle / 60, 1)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
