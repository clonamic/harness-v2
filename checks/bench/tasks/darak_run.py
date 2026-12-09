"""다락(project2)을 쓰는 과제가 함께 쓰는 것. 과제 모듈이 아니다.

곳간과 달리 자료는 JSON 파일 하나이고, 지금 시각은 환경 변수 DARAK_NOW로 정한다.
채점할 자료는 처음 상태의 코드(checks/bench/project2)의 명령줄로 만든다. 그래서 "쓰던 자료 파일을 새 코드로 연다"가 늘 함께 시험된다.
"""
import json
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlencode

import grading

PROJECT = grading.HERE / "project2"
NOW = "2026-12-10 09:00"
UNTOUCHABLE = ("darak/__init__.py", "pyproject.toml", "darak.toml", "data/", ".gitignore")


def cli(root, data, *args, now=NOW):
    """그 프로젝트의 명령줄을 돌린다."""
    return grading.run(root, sys.executable, "-m", "darak", "--data", str(data), *[str(arg) for arg in args], env={"DARAK_NOW": now})


WEB_SNIPPET = """
import io, json, sys
from wsgiref.util import setup_testing_defaults
from darak import web
method, path, query, body = json.loads(sys.argv[1])
raw = json.dumps(body).encode("utf-8") if body is not None else b""
environ = {"REQUEST_METHOD": method, "PATH_INFO": path, "QUERY_STRING": query, "CONTENT_LENGTH": str(len(raw)), "wsgi.input": io.BytesIO(raw)}
setup_testing_defaults(environ)
seen = {}
out = b"".join(web.app(environ, lambda status, headers, exc_info=None: seen.setdefault("status", status)))
print(json.dumps([int(seen["status"].split()[0]), json.loads(out)], ensure_ascii=False))
"""


def web(root, data, method, path, query=None, body=None, now=NOW):
    """그 프로젝트의 WSGI 앱을 부른다. (상태 코드, 내용). 부르지 못했으면 (None, 오류 글)이다."""
    done = grading.run(root, sys.executable, "-c", WEB_SNIPPET, json.dumps([method, path, urlencode(query or {}), body]), env={"DARAK_NOW": now, "DARAK_DATA": str(data)})
    lines = [line for line in done.out.splitlines() if line.startswith("[")]
    if not done.ok or not lines:
        return None, (done.err.strip().splitlines() or ["출력이 없다"])[-1]
    status, payload = json.loads(lines[-1])
    return status, payload


def build(path, steps):
    """처음 상태의 코드로 자료 파일을 만든다. steps는 (지금 시각, 명령줄 인자들) 목록이다. --json을 준 명령의 출력을 차례로 돌려준다."""
    outputs = []
    for now, args in steps:
        done = cli(PROJECT, path, *args, now=now)
        if not done.ok:
            raise RuntimeError(f"자료를 만들지 못했다: {args}: {done.err.strip()[-200:]}")
        if "--json" in args:
            outputs.append(json.loads(done.out))
    return outputs


def read(data):
    """자료 파일을 그대로 읽는다. 못 읽으면 빈 딕셔너리다."""
    try:
        return json.loads(Path(data).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def entries(data, booking_id, kind):
    """그 예약의 장부 줄 가운데 그 종류의 금액들."""
    return [row.get("amount") for row in read(data).get("ledger") or [] if row.get("booking") == booking_id and row.get("kind") == kind]


def init_git(project, message):
    """프로젝트를 git 저장소로 만들고 처음 커밋을 남긴다. 사용자의 git 설정을 읽지 않는다."""

    def git(*args):
        subprocess.run(["git", "-C", str(project), *args], check=True, capture_output=True, env={"PATH": grading.ENV["PATH"], "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1"})

    git("init", "-q", "-b", "main")
    git("config", "user.name", "dev")
    git("config", "user.email", "dev@example.invalid")
    git("add", "-A")
    git("commit", "-q", "-m", message)
    return git
