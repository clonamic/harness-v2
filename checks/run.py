"""하네스 검사. 명령 하나로 전부 돈다.

    python3.14 checks/run.py

검사는 hosts/에 있는 환경마다 돈다. 환경마다 다른 것은 그 파일에서 읽는다. 환경을 더해도 이 파일은 고치지 않는다.

1. source/에 실제 모델 이름, 도구 이름, 환경 이름, 옮겨 온 곳의 이름이 나오면 실패한다. 이름은 hosts/에서 읽는다.
2. 꾸러미를 다시 만든 결과가 dist/와 다르면 실패한다.
3. 상시 글이 4천 자나 1만 바이트를 넘으면 실패한다.
4. 꾸러미의 모양: 매니페스트가 그 환경이 읽는 자리 한 곳에만 있는지, 훅 설정에 그 환경이 거는 모드만 있는지,
   상시 글이 세션 시작 훅과 규칙 파일 가운데 한 길로만 가는지, 사용자만 켜는 스킬의 표시가 그 환경이 읽는 자리에 있는지 본다.
   그 환경의 검증 명령(hosts/의 validate)이 이 컴퓨터에 있으면 꾸러미에 돌리고, 없으면 건너뛴다.
   마켓플레이스로 설치하는 환경(hosts/의 marketplace)은 저장소 루트의 그 파일이 꾸러미를 가리키는지 본다.
5. dist/의 훅을 꾸러미에 적힌 명령 그대로, 그 환경이 훅을 돌리는 자리에서, 그 환경의 입력 모양으로 돌린다.
   글을 넣는 모양, 막는 방법, 아무것도 하지 않을 때의 출력이 hosts/에 적힌 대로가 아니면 실패한다.
   조건이 안 맞는 입력과 하위 에이전트의 대화에서는 아무것도 하지 않는지도 본다.
6. clonamic-mode: 사용자의 글로만, 그 세션만 켜지고 꺼지는지 본다. 낡은 상태가 지워지는지도 본다.
   첫 줄이 켜는 명령이고 그 아래에 글이 있으면 켜고 그 글이 요청이라고 알리는지, 다른 꼴은 바꾸지 않는지 본다.
   꺼진 세션에서 코드 파일을 처음 고쳤을 때만 알리라는 글을 넣는지 본다. 문서 파일, 두 번째, 켜진 세션, 하위 에이전트에는 넣지 않는다.
7. 지금 매핑: 스킬에 적힌 명령 그대로 돌려서, 등급 표와 hosts/의 대응대로 나오는지 본다.
   하위 에이전트를 띄울 때 넘길 수 없는 것이 있는 환경은 그 사실이 한 줄로 나오는지 본다.
8. 색인: 목록에 올라가지 않은 글, 가리키는 곳이 없는 경로, 한국어가 아닌 이름이 있으면 실패한다.
   색인은 얇게 둔다. 글마다의 "언제 여는가" 줄은 목록 글에 있고, 색인에는 원칙의 이름만 있는지, 색인이 1만 바이트를 넘지 않는지 본다.
9. 설정 파일: 기본값, custom, 칸 하나, 환경의 모델 이름이 매핑에 그대로 풀리는지, 못 쓰는 값은 무시하고 알리는지 본다.
   스킬에 적힌 명령으로 고쳤을 때 모르는 열쇠가 남는지, 쓰다가 실패해도 옛 파일이 그대로인지, 읽는 명령이 아무것도 쓰지 않는지 본다.
10. 설정 화면: 꾸러미의 서버를 띄워 요청을 보낸다. 토큰과 Host가 맞아야 받는지, 포트가 쓰는 중이면 옮기는지,
    저장하면 파일을 쓰고 꺼지는지, 탭을 닫거나 쓰지 않으면 꺼지는지, 화면을 못 띄우는 곳에서는 글로 보여 주는지 본다.
    hosts/에 적은 방법만으로 환경과 모델을 찾는지도 본다.
11. 파이썬 판: 이 컴퓨터에 있는 파이썬마다 훅의 모드와 설정 스크립트를 돌려, 검사를 돌리는 파이썬과 같은 출력이 나오는지 본다.
    하한(PYTHON_LOWEST)부터 PYTHON_NEWEST까지의 판 가운데 없는 것은 건너뛰고 건너뛴 판을 출력에 적는다.
12. 판 번호: VERSION 한 곳에만 있고, 모든 환경의 두 꾸러미 매니페스트, README 첫머리, 변경 기록(CHANGELOG.md)의 맨 위 판이 그 번호와 같은지 본다.

검사는 임시 폴더를 하네스 집으로 쓴다. 사용자의 ~/.clonamic은 읽지도 쓰지도 않는다.
검사는 브라우저를 열지 않는다. 화면은 --no-browser로 띄우고, 브라우저를 여는 길은 가짜 브라우저로 본다.
검사는 환경의 모델 목록 명령을 돌리지 않는다. 이름이 같고 아무것도 찍지 않는 가짜가 먼저 잡히게 한다.

dist/를 건드리지 않고 돌리려면 꾸러미를 다른 폴더에 만들고 그 폴더를 알려 준다. 여럿이 같은 저장소에서 일할 때 쓴다.

    python3.14 tools/build.py --out <폴더> && CLONAMIC_HARNESS_DIST=<폴더> python3.14 checks/run.py
"""
import filecmp
import http.client
import importlib.util
import itertools
import json
import os
import re
import shlex
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock
from urllib.parse import parse_qs, urlsplit

sys.dont_write_bytecode = True  # 원본의 스크립트를 불러와도 source/에 __pycache__를 남기지 않는다
ROOT = Path(__file__).resolve().parent.parent
DIST = Path(os.environ.get("CLONAMIC_HARNESS_DIST") or ROOT / "dist")
COMMON = ROOT / "source" / "common"
CODING = ROOT / "source" / "coding"
HOSTS = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((ROOT / "hosts").glob("*.json"))]
ALWAYS_ON_LIMIT = 4000  # 글자
ALWAYS_ON_BYTES = 10000  # 바이트. 훅이 넣는 글의 한도가 가장 작은 환경의 값이다
KOREAN = "다 고쳤습니다. 확인하지 못한 건 없습니다."
ENGLISH = "All three items are done and verified."
FENCED = "```text\n" + ENGLISH + "\n```"
# 공용 훅과 서버 플러그인의 끝 검사에 같은 입력을 준다.
PROSE_CASES = [
    ("a" * 65536, True),
    (FENCED + " 확인했습니다. [문서](https://example.org/long)와 `some English code`도 봤습니다.", False),
    (r"수정했습니다. src/long_english_filename.py C:\work\long_english_filename.py", False),
    ("`code`src/long_english_filename.py " + ENGLISH, True),
    ("[a](some-file)" + ENGLISH.replace(" ", ""), True),
    ("경로는 https://example.org/path " + ENGLISH, True),
]
# 설정 화면을 띄우지 않고 불러와서 순수 함수를 부른다. 첫 인자는 page.py의 경로다. 꾸러미에 바이트코드를 남기지 않는다.
PAGE_FUNCTIONS = """
import importlib.util, json, sys
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("page", sys.argv[1])
page = importlib.util.module_from_spec(spec)
spec.loader.exec_module(page)
draft = {"grade": "harness-custom", "cells": {"harness-custom": {"작업": {"model": "model-max"}}}, "models": {"모르는 환경": {}}}
print(json.dumps([page.resolve(draft), page.resolve({}), page.names([" a ", "a", "", "b\\n"]), page.listed({})], ensure_ascii=False, sort_keys=True))
"""
HANGUL = re.compile("[가-힣]")
# 옮겨 온 곳의 이름과, hosts/에서 읽을 수 없는 환경의 다른 이름. 대소문자를 가리지 않는다.
OUTSIDE_NAMES = ("pstack", "poteto", "mattpocock", "cursor", "cursor-team-kit", "bugbot", "antigravity")
USER_COMMANDS = ("clonamic-mode", "clonamic-mode-setting")  # 접두어가 없어도 되는 스킬
SECTIONS = ("principles", "playbooks", "methods")  # 색인에 올리는 폴더
LISTS = {"principles": "PRINCIPLES.md", "playbooks": "PLAYBOOKS.md", "methods": "METHODS.md"}  # 폴더마다의 목록 글
ROOT_POINTER = re.compile(r"`([A-Z]+\.md)`")  # 꾸러미 맨 위의 글을 가리키는 경로
INDEX_BYTES = 10_000  # 색인은 켠 세션마다 통째로 읽는다. 상시 글과 같은 한도를 둔다
POINTER = re.compile(r"`((?:%s)/[\w./-]+)`" % "|".join(SECTIONS))
VERSION_FILE = ROOT / "VERSION"  # 판 번호의 원본. 빌드가 모든 꾸러미의 매니페스트에 넣는다
SEMVER = re.compile(r"\d+\.\d+\.\d+")
RELEASE = re.compile(r"^## (\d+\.\d+\.\d+) - (\d{4}-\d{2}-\d{2})$", re.M)  # 변경 기록의 판 머리
PATH = os.environ["PATH"]  # 검사가 가짜 명령을 얹기 전의 것
PYTHON_LOWEST = (3, 9)  # 꾸러미의 훅과 스크립트가 도는 가장 낮은 파이썬. 문서에 적은 하한과 같다
PYTHON_NEWEST = (3, 15)  # 판마다 견줘 보는 가장 높은 파이썬
# 꾸러미를 그 환경의 눈으로 검증하는 명령의 자리. 이 컴퓨터에 없으면 None이다.
VALIDATORS = {host["host"]: shutil.which(host["validate"][0]) for host in HOSTS if "validate" in host}


def load(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BUILD = load(ROOT / "tools" / "build.py")
INPUT = load(ROOT / "source" / "shared" / "hooks" / "host.py").INPUT  # 훅이 입력을 읽는 공통 이름과, 환경이 적지 않았을 때의 필드
HOME = load(ROOT / "source" / "shared" / "hooks" / "home.py")  # 설정 열쇠와 쓸 수 있는 값, 개인 규칙의 상한


def pythons():
    """이 컴퓨터에 있는 파이썬을 판마다 하나씩 {(3, 9): 경로}로 돌려준다. 이름은 python3.N, python3, 시스템의 python3에서 찾는다."""
    found = {}
    names = ["/usr/bin/python3", "python3", *(f"python3.{minor}" for minor in range(PYTHON_LOWEST[1], PYTHON_NEWEST[1] + 1))]
    for path in filter(None, (shutil.which(name, path=PATH) for name in names)):
        result = subprocess.run([path, "-I", "-c", "import sys; print(*sys.version_info[:2])"], capture_output=True, text=True, timeout=30)
        if result.returncode == 0:
            found.setdefault(tuple(map(int, result.stdout.split())), path)
    return found


def package(host, source=COMMON):
    return DIST / host["host"] / json.loads((source / "plugin.json").read_text(encoding="utf-8"))["name"]


def files(root):
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file())


def commands(data):
    """훅 설정에 적힌 명령을 모두 꺼낸다."""
    if isinstance(data, dict):
        return [v for k, v in data.items() if k == "command"] + [c for v in data.values() for c in commands(v)]
    return [c for v in data for c in commands(v)] if isinstance(data, list) else []


def hook(plugin, mode, payload, host=None, python=None):
    """훅을 돌린다. python을 주면 명령의 python3 대신 그 파이썬으로 돌린다."""
    stdin = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
    if host is None:
        command = [python or sys.executable, str(plugin / "hooks" / "hook.py"), mode]
        return subprocess.run(command, input=stdin, capture_output=True, timeout=30)
    # 환경이 실제로 돌리는 명령 그대로 돌린다. 꾸러미의 훅 설정에 그 명령이 적혀 있어야 한다. 명령 속 ${이름}은 꾸러미 폴더다.
    hooks = host["hooks"]
    command = hooks["command"].replace("{mode}", mode)
    written = commands(json.loads((plugin / hooks["config"]).read_text(encoding="utf-8")))
    assert command in written, f"{plugin.name}의 훅 설정에 없는 명령이다: {command}"
    if python:
        assert command.startswith("python3 "), command
        command = shlex.quote(python) + command.removeprefix("python3")
    env = {**os.environ, **{name: str(plugin) for name in re.findall(r"\$\{(\w+)\}", command)}}
    # 그 환경이 훅을 돌리는 자리에서 돌린다. 꾸러미 폴더라고 적지 않은 환경은 꾸러미와 상관없는 폴더다.
    cwd = plugin if hooks.get("cwd") == "plugin" else tempfile.gettempdir()
    return subprocess.run(command, shell=True, cwd=cwd, env=env, input=stdin, capture_output=True, timeout=30)


def owner(host, mode):
    """그 모드를 거는 꾸러미. 두 플러그인이 같은 모드를 걸면 common의 것이다."""
    for source in (COMMON, CODING):
        if mode in json.loads((source / "plugin.json").read_text(encoding="utf-8"))["hooks"]:
            return package(host, source)
    raise AssertionError(f"{mode}를 거는 플러그인이 없다")


def nest(path, value):
    """점으로 이은 이름을 안쪽 묶음으로 편다."""
    for key in reversed(path.split(".")):
        value = {key: value}
    return value


def offs(spec):
    """그 모드가 동작하지 않게 되는 길. Checks.payload에 False로 넘기는 이름이다."""
    return [name for name, key in (("when", "when"), ("main", "main-only")) if key in spec]


def idle(host, mode):
    """그 모드가 아무것도 하지 않을 때 내야 하는 출력."""
    spec = host["hooks"]["events"][mode]
    return json.dumps(spec["idle"]).encode() if "idle" in spec else b""


def filled(shape, output):
    """output이 shape의 "{text}" 자리에 글을 채운 것인지 보고, 그 글을 돌려준다."""
    head, tail = json.dumps(shape).split('"{text}"')
    got = json.dumps(json.loads(output))
    assert got.startswith(head) and got.endswith(tail), f"모양이 다르다: {got}"
    return json.loads(got[len(head) : len(got) - len(tail)])


def injected(host, mode, result):
    """훅이 돌려준 것이 hosts/에 적힌 모양인지 보고, 그 안에 넣은 글을 돌려준다. 넣은 것이 없으면 None이다."""
    assert result.returncode == 0, result.stderr.decode()
    if result.stdout == idle(host, mode):
        return None
    event = host["hooks"]["events"][mode]["event"]
    return filled(json.loads(json.dumps(host["hooks"]["context_shape"]).replace("{event}", event)), result.stdout)


def take(shape, data):
    """data에서 shape의 "{text}" 자리에 든 글을 떼어 내 (남은 것, 글)로 돌려준다. 맞지 않으면 (data, None)이다.

    묶음은 열쇠마다 따라가고, 목록은 마지막 항목이 shape의 항목이다(알림은 넣는 글 뒤에 붙는다). 떼어 내고 빈 것은 지운다.
    """
    if shape == "{text}":
        return (None, data) if isinstance(data, str) else (data, None)
    if isinstance(shape, dict) and isinstance(data, dict) and set(shape) <= set(data):
        rest, found = dict(data), None
        for key, inner in shape.items():
            left, text = take(inner, rest[key])
            if text is None:
                return data, None
            if text or found is None:  # 글이 든 자리가 고정된 빈 글보다 앞선다
                found = text
            if left in (None, {}, []):
                del rest[key]
            else:
                rest[key] = left
        return rest, found
    if isinstance(shape, list) and isinstance(data, list) and data and len(shape) == 1:
        left, text = take(shape[0], data[-1])
        if text is None:
            return data, None
        return data[:-1] + ([] if left in (None, {}, []) else [left]), text
    return (data, None) if shape != data else (None, "")


def noticed(host, mode, result):
    """훅의 출력에서 hosts/에 적힌 알림을 떼어 내 (알림을 뺀 표준 출력, 알림 글)로 돌려준다. 알림이 없으면 글은 None이다."""
    assert result.returncode in (0, 2), result.stderr.decode()
    shape = host["hooks"].get("notice", {}).get(mode)
    if shape is None or not result.stdout or result.returncode:
        return result.stdout, None
    rest, text = take(shape, json.loads(result.stdout))
    if text is None:
        return result.stdout, None
    if rest is None or rest == {} and idle(host, mode) == b"":
        return b"", text
    return json.dumps(rest).encode(), text


def blocked(host, mode, result):
    """훅이 hosts/에 적힌 방법으로 막았으면 그 까닭을, 지나가게 했으면 None을 돌려준다."""
    how = host["hooks"]["block"]
    assert how == "exit-2-stderr" or isinstance(how, dict), how
    if how == "exit-2-stderr" and result.returncode == 2:
        assert result.stdout == b"", result.stdout.decode()
        return result.stderr.decode()
    assert (result.returncode, result.stderr) == (0, b""), result.stderr.decode()
    if result.stdout == idle(host, mode):
        return None
    assert isinstance(how, dict), f"막지 않았는데 출력이 있다: {result.stdout.decode()}"
    return filled(how[mode], noticed(host, mode, result)[0])


def edit(session, *paths, patch=False):
    """파일을 고친 도구 호출의 입력(공통 이름). 경로를 바로 받는 도구의 모양이거나, patch면 패치 글을 받는 도구의 모양이다."""
    if patch:
        body = "".join(f"*** Update File: {path}\n@@\n-a\n+b\n" for path in paths)
        given = {"command": f"*** Begin Patch\n{body}*** End Patch\n"}
    else:
        given = {"file_path": paths[0]}
    return {"session": session, "tool-input": given}


def stop(message, already=False):
    """끝 검사가 받는 입력을 공통 이름으로 적은 것."""
    return {"last-answer": message, "already-blocked": already}


def card(question, *options):
    """질문 카드 검사가 받는 입력을 공통 이름으로 적은 것. 선택지는 글 하나이거나 (제목, 설명)이다."""
    options = [option if isinstance(option, str) else dict(zip(("label", "description"), option)) for option in options]
    return {"tool-input": {"questions": [{"question": question, "options": options}]}}


def free_port():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def written(skill):
    """스킬에 적힌 명령. 검사는 이 명령을 스킬 폴더에서 그대로 돌린다."""
    return re.findall(r"^python3 -I .+$", (skill / "SKILL.md").read_text(encoding="utf-8"), re.M)


def run(command, skill, **env):
    return subprocess.run(command, shell=True, cwd=skill, env={**os.environ, **env}, capture_output=True, timeout=30)


def shown(result, host=None):
    """지금 매핑 글을 (첫 줄, 표의 줄, 무시한 설정의 줄)로 나눈다. 환경을 여럿 보여 주는 글에서는 host의 표만 본다."""
    out = result.stdout.decode()
    lines = out.splitlines()
    first = next(line for line in lines if line.startswith("등급: "))
    table = next(part for part in out.split("환경: ") if part.startswith(f"{host}\n")) if host else out
    ignored = out.partition("무시한 설정 (기본값을 썼다):\n")[2].partition("\n\n")[0]
    return first, [line for line in table.splitlines() if line.startswith("| ")][1:], [line[2:] for line in ignored.splitlines() if line.startswith("- ")]


def expected_effort(host, table, tier, model_value, effort_name, effort_max=None, cached=None):
    """티어 최소 강도와 모델 허용 강도(캐시 → model-efforts → effort-patterns → effort-values)·effort_max 상한으로 강도를 푼다."""
    order = table["effort-order"]
    emax = effort_max or table["effort-max"]["default"]
    wanted = emax if effort_name == "최고" else host["effort"][effort_name]
    tier_min = table["tier-min-effort"].get(tier)
    target = tier_min if tier_min in order and wanted in order and order.index(wanted) < order.index(tier_min) else wanted

    candidates = [model_value] if model_value else []
    session_model = host.get("session-models", {}).get(tier)
    if session_model and model_value == host["models"].get(tier) and session_model not in candidates:
        candidates.append(session_model)

    allowed = None
    host_cache = (cached or {}).get(host["host"], {})
    for name in candidates:
        if name in host_cache:
            allowed = host_cache[name]
            break
    if allowed is None:
        for name in candidates:
            if name in host.get("model-efforts", {}):
                allowed = host["model-efforts"][name]
                break
    if allowed is None:
        for name in candidates:
            for rule in host.get("effort-patterns", []):
                if re.search(rule["match"], name, re.I):
                    allowed = rule["efforts"]
                    break
            if allowed is not None:
                break
    if allowed is None:
        allowed = host.get("effort-values")

    max_idx = order.index(emax)
    usable = [v for v in order if (not allowed or v in allowed) and order.index(v) <= max_idx] or [v for v in order if order.index(v) <= max_idx]
    if target in usable:
        return target
    target_idx = order.index(target)
    below = [v for v in usable if order.index(v) <= target_idx]
    return below[-1] if below else usable[0]


# 모드마다 제대로 된 입력. 훅이 아무것도 막지 않고 지나가는 입력이다.
WELL = {"prompt-submit": {"prompt": "안녕"}, "stop": stop(KOREAN), "question-card": card("어느 쪽?", "복사"), "after-edit": edit("s", "a.md")}


class Page:
    """띄워 둔 설정 화면. 주소에서 포트와 토큰을 읽어 요청을 보낸다."""

    def __init__(self, address):
        url = urlsplit(address)
        self.address, self.port, self.token = address, url.port, parse_qs(url.query)["token"][0]

    def ask(self, method, path, body=None, token=None, host=None):
        """(상태 코드, 머리말, 본문)을 돌려준다. token과 host를 주면 그 값으로 바꿔 보낸다."""
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        try:
            sep = "&" if "?" in path else "?"
            connection.request(
                method,
                f"{path}{sep}token={self.token if token is None else token}",
                body=None if body is None else json.dumps(body).encode(),
                headers={"Host": host or f"127.0.0.1:{self.port}"},
            )
            response = connection.getresponse()
            return response.status, response.headers, response.read()
        finally:
            connection.close()

    def state(self):
        return json.loads(self.ask("GET", "/state")[2])

    def gone(self, within):
        """그 시간 안에 꺼지는가. 토큰 없는 요청으로 두드리므로, 그런 요청이 서버를 붙잡아 두면 여기서 걸린다."""
        end = time.monotonic() + within
        while time.monotonic() < end:
            try:
                self.ask("GET", "/", token="")
            except (OSError, http.client.HTTPException):
                return True
            time.sleep(0.1)
        return False

    def close(self):
        try:
            self.ask("POST", "/bye")
        except (OSError, http.client.HTTPException):  # 이미 꺼졌다
            pass


class Checks(unittest.TestCase):
    def setUp(self):
        # 검사마다 새 임시 폴더를 하네스 집으로 쓴다. 검사가 띄우는 명령도 이 값을 물려받는다.
        # BROWSER는 안전망이다. 어느 명령이 --no-browser를 빠뜨려도 진짜 브라우저 대신 아무 일도 하지 않는 명령이 돈다.
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.scratch = Path(self.enterContext(tempfile.TemporaryDirectory()))  # 검사가 만들어 쓰는 파일을 두는 곳
        # 환경의 모델 목록 명령은 진짜를 돌리지 않는다. 이름이 같고 아무것도 찍지 않는 가짜가 먼저 잡히게 한다.
        quiet = self.scratch / "bin"
        quiet.mkdir()
        for host in HOSTS:
            for key in ("list-models", "list-efforts"):
                if key in host:
                    fake = quiet / host[key]["command"][0]
                    fake.write_text("#!/bin/sh\n", encoding="utf-8")
                    fake.chmod(0o755)
        env = {"CLONAMIC_HARNESS_HOME": str(self.home), "BROWSER": "true", "PATH": f"{quiet}{os.pathsep}{PATH}"}
        self.enterContext(mock.patch.dict(os.environ, env))

    def payload(self, host, mode, said=None, when=True, main=True):
        """공통 이름으로 적은 입력을 그 환경의 훅이 받는 모양으로 바꾼다. 그 모드가 동작할 조건도 채운다.

        when=False면 조건이 안 맞는 입력을, main=False면 하위 에이전트의 대화에서 온 입력을 만든다.
        """
        hooks = host["hooks"]
        spec, data = hooks["events"][mode], {}
        for name, value in (said or {}).items():
            how = (INPUT | hooks.get("input", {}))[name]
            if isinstance(how, dict):
                # 대화 기록 파일에서 읽는 환경. 맞는 줄 가운데 글이 있는 마지막 줄만 읽는지 보려고 다른 줄을 섞는다.
                rows = [how["where"] | {how["text"]: ENGLISH}, how["where"] | {how["text"]: value}, {how["text"]: ENGLISH}, how["where"] | {how["text"]: ""}]
                handle, file = tempfile.mkstemp(dir=self.scratch, suffix=".jsonl")
                with os.fdopen(handle, "w", encoding="utf-8") as transcript:
                    transcript.write("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows) + '{"쓰다 만 줄')
                how, value = how["transcript"], file
            data |= nest(how, value)
        for field, value in spec.get("when", {}).items():
            data[field] = value if when else value + 1 if isinstance(value, int) else [value]
        if "main-only" in spec:
            here, root = spec["main-only"]
            data[here] = data[root] = data.get(here) or data.get(root) or "main"
            if not main:
                data[root] = "parent-of-" + data[here]
        return data

    def open_page(self, plugin, flags="", port=0, browser=False, **env):
        """스킬에 적힌 명령으로 설정 화면을 띄운다. 명령은 서버를 기다리지 않고 돌아와야 한다.

        포트는 비어 있는 것을 골라 준다. port=None이면 명령의 기본 포트를 쓴다.
        검사가 서버를 잊고 둬도 60초면 꺼진다. 명령이 그보다 먼저(30초) 돌아오지 않으면 서버를 기다린 것이다.
        """
        skill = plugin / "skills" / "clonamic-mode-setting"
        command = written(skill)[0].split(" --models")[0] + ("" if browser else " --no-browser") + f" --idle 60 {flags}"
        if port is not None:
            command += f" --port {port or free_port()}"
        # 화면이 있는 곳처럼 돌린다. 화면 변수가 없는 리눅스나 SSH로 들어온 곳에서 검사를 돌려도 글로 보여 주는 길로 빠지지 않는다.
        result = run(command, skill, **{"DISPLAY": ":0", "SSH_CONNECTION": "", "SSH_TTY": "", **env})
        address = re.search(r"^설정 화면: (http://127\.0\.0\.1:\d+/\?token=\S+)$", result.stdout.decode(), re.M)
        self.assertTrue(result.returncode == 0 and address, result.stdout.decode() + result.stderr.decode())
        page = Page(address[1])
        self.addCleanup(page.close)
        self.assertEqual(page.ask("GET", "/")[0], 200, "명령이 돌아온 뒤에도 서버는 돌고 있어야 한다")
        return page

    def test_source_uses_common_names_only(self):
        # 소문자 일반 영단어 도구 이름(예: subagent, question)은 본문 영어 문장에 자연스럽게 나오므로 백틱 안의 코드 참조만 잡는다.
        plain_english_tools = {"subagent", "question"}
        tools, quoted_tools, names = set(), set(), set(OUTSIDE_NAMES)  # names는 모델 이름과 환경 이름이고 대소문자를 가리지 않는다
        for host in HOSTS:
            for value in host["tools"].values():
                for item in ([value] if isinstance(value, str) else value):
                    (quoted_tools if item in plain_english_tools else tools).add(item)
            names.update(host["models"].values(), host.get("session-models", {}).values())
            names.update({host["host"], host.get("detect", {}).get("command", host["host"])})
        word = r"(?<![A-Za-z0-9_-])(?:{})(?![A-Za-z0-9_-])"
        patterns = [
            re.compile(word.format("|".join(map(re.escape, sorted(tools))))),
            re.compile(word.format("|".join(map(re.escape, sorted(names)))), re.I),
        ]
        if quoted_tools:
            patterns.append(re.compile(r"`(?:{})`".format("|".join(map(re.escape, sorted(quoted_tools))))))
        found = []
        for path in sorted(p for p in (ROOT / "source").rglob("*") if p.is_file()):
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                for pattern in patterns:
                    found += [f"{path.relative_to(ROOT)}:{number}: {m.group()}" for m in pattern.finditer(line)]
        self.assertEqual(found, [], "source/에는 공통 이름만 쓴다")

    def test_dist_matches_a_fresh_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            build = [sys.executable, str(ROOT / "tools" / "build.py"), "--out", tmp]
            result = subprocess.run(build, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr.decode())
            fresh, dist = Path(tmp), DIST
            self.assertEqual(files(dist), files(fresh), "dist/의 파일 목록이 새로 만든 것과 다르다")
            _, differ, errors = filecmp.cmpfiles(dist, fresh, files(fresh), shallow=False)
            self.assertEqual(differ + errors, [], "dist/의 내용이 새로 만든 것과 다르다")

    def test_git_ignores_nothing_in_dist(self):
        """설치는 저장소의 dist/에서 읽는다. 전역 무시 규칙에 걸린 파일은 만들어져도 커밋되지 않는다."""
        if not shutil.which("git"):
            self.skipTest("git이 이 컴퓨터에 없다")
        listed = subprocess.run(["git", "ls-files", "--others", "--ignored", "--exclude-standard", "--", "dist"], cwd=ROOT, capture_output=True, text=True)
        if listed.returncode:
            self.skipTest("git 저장소가 아니다")
        self.assertEqual([line for line in listed.stdout.splitlines() if "__pycache__" not in line], [], "dist/에 git이 무시하는 파일이 있다")

    def test_packages_carry_the_license_and_both_notices(self):
        """옮겨 온 글을 싣는 꾸러미는 두 원본의 저작권 고지와 허가문을 함께 싣는다. MIT의 조건이고, 설치는 꾸러미 폴더만 가져간다."""
        holders = ("Copyright (c) 2026 Lauren Tan", "Copyright (c) 2026 Matt Pocock")
        for host in HOSTS:
            for source in (COMMON, CODING):
                plugin = package(host, source)
                with self.subTest(host=host["host"], plugin=plugin.name):
                    self.assertIn("Copyright (c) 2026 clonamic", (plugin / "LICENSE").read_text(encoding="utf-8"))
                    notice = (plugin / "NOTICE").read_text(encoding="utf-8")
                    for holder in holders:
                        self.assertIn(holder, notice)
                    self.assertEqual(notice.count("Permission is hereby granted, free of charge"), len(holders), "원본마다 허가문이 통째로 있어야 한다")

    def test_always_on_fits_the_limit(self):
        text = (COMMON / "always-on.md").read_text(encoding="utf-8")
        self.assertLessEqual(len(text), ALWAYS_ON_LIMIT, f"상시 글이 {len(text)}자다")
        size = len(text.encode("utf-8"))
        self.assertLessEqual(size, ALWAYS_ON_BYTES, f"상시 글이 {size}바이트다")

    def test_manifest_sits_where_the_host_reads_it(self):
        for host in HOSTS:
            manifest = host["manifest"]
            for source in (COMMON, CODING):
                plugin = package(host, source)
                meta = json.loads((source / "plugin.json").read_text(encoding="utf-8"))
                with self.subTest(host=host["host"], plugin=plugin.name):
                    # 매니페스트는 그 환경이 읽는 자리 한 곳에만 있다. 다른 자리에 하나 더 있으면 그쪽을 읽고 훅을 놓치는 환경이 있다.
                    self.assertEqual([name for name in files(plugin) if Path(name).name == "plugin.json"], [manifest["path"]])
                    written = json.loads((plugin / manifest["path"]).read_text(encoding="utf-8"))
                    meta["version"] = VERSION_FILE.read_text(encoding="utf-8").strip()
                    self.assertEqual(written, {key: meta[key] for key in manifest["fields"]})

    def test_one_version_reaches_every_package_and_the_readme(self):
        # 판 번호는 VERSION 한 곳에만 적는다. 환경은 이 번호가 바뀌어야 갱신을 가져오므로, 꾸러미끼리나 README와 어긋나면 안 된다.
        version = VERSION_FILE.read_text(encoding="utf-8").strip()
        self.assertRegex(version, f"^{SEMVER.pattern}$")
        for source in (COMMON, CODING):
            self.assertNotIn("version", json.loads((source / "plugin.json").read_text(encoding="utf-8")), source.name)
        for host in HOSTS:
            for source in (COMMON, CODING):
                plugin = package(host, source)
                with self.subTest(host=host["host"], plugin=plugin.name):
                    written = json.loads((plugin / host["manifest"]["path"]).read_text(encoding="utf-8"))
                    self.assertEqual(written["version"], version)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn(f"지금은 {version}", readme)
        self.assertEqual(sorted(set(SEMVER.findall(readme.split("## ", 1)[0]))), [version], "README 첫머리에 다른 판 번호가 있다")
        releases = RELEASE.findall((ROOT / "CHANGELOG.md").read_text(encoding="utf-8"))
        self.assertTrue(releases, "변경 기록에 판이 없다")
        self.assertEqual(releases[0][0], version, "변경 기록의 맨 위 판이 VERSION과 다르다")
        self.assertEqual(len({number for number, _ in releases}), len(releases), "변경 기록에 같은 판이 둘 있다")
        self.assertEqual([day for _, day in releases], sorted((day for _, day in releases), reverse=True), "변경 기록이 최근 판부터가 아니다")

    def test_marketplace_points_at_the_packages(self):
        # 마켓플레이스로 설치하는 환경은 저장소 루트의 그 파일에서 꾸러미를 찾는다. 경로가 어긋나면 설치가 깨진다.
        names = [json.loads((source / "plugin.json").read_text(encoding="utf-8"))["name"] for source in (COMMON, CODING)]
        for host in HOSTS:
            if "marketplace" not in host:
                continue
            with self.subTest(host=host["host"]):
                entries = json.loads((ROOT / host["marketplace"]).read_text(encoding="utf-8"))["plugins"]
                paths = {e["name"]: e["source"] if isinstance(e["source"], str) else e["source"]["path"] for e in entries}
                self.assertEqual(paths, {name: f"./dist/{host['host']}/{name}" for name in names})

    def test_hook_config_holds_only_what_the_host_hooks(self):
        for host in HOSTS:
            hooks = host["hooks"]
            for source in (COMMON, CODING):
                plugin = package(host, source)
                asked = json.loads((source / "plugin.json").read_text(encoding="utf-8"))["hooks"]
                with self.subTest(host=host["host"], plugin=plugin.name):
                    want = {}
                    for mode in asked:
                        spec = hooks["events"].get(mode)
                        if spec is None:  # 이 환경은 이 모드를 걸지 않는다
                            continue
                        entry = handler = {"type": "command", "command": hooks["command"].replace("{mode}", mode)}
                        if "tool" in spec or "matcher" in spec:
                            entry = {"matcher": host["tools"][spec["tool"]] if "tool" in spec else spec["matcher"], "hooks": [handler]}
                        elif hooks.get("wrap") != "matcher-only":
                            entry = {"hooks": [handler]}
                        want.setdefault(spec["event"], []).append(entry)
                    config = plugin / hooks["config"]
                    if not want:
                        self.assertFalse(config.exists(), "거는 모드가 없으면 훅 설정도 없다")
                        continue
                    root = hooks.get("root", "hooks").replace("{plugin}", plugin.name)
                    self.assertEqual(json.loads(config.read_text(encoding="utf-8")), {root: want})

    def test_always_on_reaches_the_host_one_way(self):
        # 상시 글은 세션 시작 훅이 넣거나 그 환경이 읽는 규칙 파일로 들어간다. 두 길로 함께 가지 않는다.
        text = (COMMON / "always-on.md").read_text(encoding="utf-8")
        self.assertFalse(text.startswith("---"), "규칙 파일로도 나가므로 머리말 없는 평문이다")
        for host in HOSTS:
            plugin = package(host)
            with self.subTest(host=host["host"]):
                if "always-on" not in host:
                    self.assertEqual((plugin / "always-on.md").read_text(encoding="utf-8"), text)
                    continue
                self.assertEqual((plugin / host["always-on"]["path"]).read_text(encoding="utf-8"), text)
                # 규칙 파일로 넣는 환경의 세션 시작 훅은 설정과 개인 규칙만 넣는다. 기본값에서는 아무것도 넣지 않는다.
                if "session-start" in host["hooks"]["events"]:
                    self.assertIsNone(injected(host, "session-start", hook(plugin, "session-start", self.payload(host, "session-start"), host)))
                self.assertFalse((plugin / "always-on.md").exists(), "상시 글이 두 벌이다")
                self.assertFalse((package(host, CODING) / host["always-on"]["path"]).exists(), "상시 글이 없는 꾸러미다")

    def test_host_validators_accept_the_packages(self):
        ran = 0
        for host in HOSTS:
            tool = VALIDATORS.get(host["host"])
            if not tool:
                continue
            for source in (COMMON, CODING):
                with self.subTest(host=host["host"], plugin=package(host, source).name):
                    command = [tool, *host["validate"][1:], str(package(host, source))]
                    result = subprocess.run(command, cwd=self.scratch, env={**os.environ, "PATH": PATH}, stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
                    self.assertEqual(result.returncode, 0, result.stdout.decode() + result.stderr.decode())
                    ran += 1
        if not ran:
            self.skipTest("꾸러미를 검증하는 명령이 이 컴퓨터에 없다")

    def test_host_extra_files_are_copied_and_valid(self):
        node = shutil.which("node", path=PATH)
        for host in HOSTS:
            for dest, src in host.get("extra", {}).items():
                origin = ROOT / "hosts" / src
                for source in (COMMON, CODING):
                    plugin = package(host, source)
                    built = plugin / dest
                    with self.subTest(host=host["host"], plugin=plugin.name, file=dest):
                        self.assertTrue(built.is_file(), f"{dest}가 꾸러미에 없다")
                        self.assertTrue(filecmp.cmp(built, origin, shallow=False))
                        if built.suffix == ".js" and node:
                            check = subprocess.run([node, "--check", str(built)], capture_output=True, text=True, timeout=30)
                            self.assertEqual(check.returncode, 0, check.stderr)

    def test_opencode_adapter_surfaces_hook_failures_once_per_session(self):
        node = shutil.which("node", path=PATH)
        if not node:
            self.skipTest("node가 이 컴퓨터에 없다")
        opencode = next((h for h in HOSTS if h["host"] == "opencode"), None)
        if not opencode:
            self.skipTest("opencode 환경 정의가 없다")
        runner = """
import assert from "node:assert/strict";
import fs from "node:fs";
import { pathToFileURL } from "node:url";
const mod = (await import(pathToFileURL(process.argv[1]).href)).default;
const calls = [];
let failOnce = true;
let puts = 0;
let question;
let promptHook = null;
const ctx = {
  location: { directory: process.cwd() },
  session: {
    get: async () => ({ id: "s1", parentID: null }),
    instructions: { entry: { list: async () => [], put: async () => { puts++; } } },
    hook: async (name, fn) => {
      if (name === "prompt") promptHook = fn;
      return { dispose: async () => {} };
    },
    synthetic: async (payload) => {
      if (failOnce) {
        failOnce = false;
        throw Error("첫 알림 전송 실패");
      }
      calls.push(payload);
    },
  },
  tool: { hook: async (_, fn) => { question = fn; return { dispose: async () => {} }; } },
  skill: { transform: async () => ({ dispose: async () => {} }) },
  command: { transform: async () => ({ dispose: async () => {} }) },
  agent: { transform: async () => ({ dispose: async () => {} }) },
};
const cleanup = await mod.setup(ctx);
const ask = (text) => question({ sessionID: "s1", tool: "question", input: { questions: [{ question: text }] } });
await ask("무엇을 할까요?");
if (process.argv[2] === "healthy") await assert.rejects(ask("Which one?"), /질문 카드는 한국어/);
await promptHook({ sessionID: "s1", prompt: { text: "안녕" } });
if (process.argv[2] === "missing") {
  fs.copyFileSync(process.argv[3], new URL("./hooks/hook.py", pathToFileURL(process.argv[1])));
}
await promptHook({ sessionID: "s1", prompt: { text: "다시 안녕" } });
if (["healthy", "missing", "choices.md"].includes(process.argv[2])) assert.equal(puts, 1);
await cleanup();
process.stdout.write(JSON.stringify(calls));
"""
        for label, tamper, pattern in (
            ("choices.md", lambda p: (p / "choices.md").unlink(), r"clonamic 하네스\(clonamic-harness-common\).*choices\.md"),
            ("hook.py", lambda p: (p / "hooks" / "hook.py").write_text("def broken(:\n", encoding="utf-8"), r"clonamic 하네스\(clonamic-harness-common\).*훅 실행이 실패했습니다.*SyntaxError"),
            ("missing", lambda p: (p / "hooks" / "hook.py").unlink(), "종료 코드 2"),
            ("shape", lambda p: (p / "hooks" / "hook.py").write_text("print('[]')"), "출력 형식 오류"),
            ("large", lambda p: (p / "hooks" / "hook.py").write_text("print('가' * 100000)"), "출력 크기 초과"),
            ("healthy", lambda p: None, None),
        ):
            with self.subTest(case=label):
                copy = self.copy(opencode, COMMON)
                tamper(copy)
                home = self.scratch / f"oc-home-{label}"
                shutil.rmtree(home, ignore_errors=True)
                home.mkdir()
                res = subprocess.run(
                    [node, "--input-type=module", "-e", runner, copy / "index.js", label, package(opencode) / "hooks/hook.py"],
                    env={**os.environ, "CLONAMIC_HARNESS_HOME": str(home), "PATH": PATH},
                    capture_output=True,
                    text=True,
                    timeout=30,
                )
                self.assertEqual(res.returncode, 0, res.stderr)
                calls = json.loads(res.stdout)
                if pattern is None:
                    self.assertEqual(calls, [])
                else:
                    self.assertEqual(len(calls), 1, calls)
                    self.assertFalse(calls[0]["resume"])
                    self.assertRegex(calls[0]["description"], pattern)
                    self.assertNotIn(str(self.scratch), calls[0]["text"])
                    self.assertEqual(calls[0]["metadata"], {"source": "clonamic-harness-common", "kind": "hook-notice"})
                    self.assertTrue((home / "harness" / "sessions" / "s1.clonamic-harness-common.warned").is_file())

    def test_hook_returns_the_host_shape(self):
        always_on = (COMMON / "always-on.md").read_text(encoding="utf-8")
        for host in HOSTS:
            plugin, events = package(host), host["hooks"]["events"]
            with self.subTest(host=host["host"]):
                if "session-start" in events:
                    result = hook(plugin, "session-start", self.payload(host, "session-start"), host)
                    self.assertEqual(injected(host, "session-start", result), None if "always-on" in host else always_on)
                if "prompt-submit" in events:
                    result = hook(plugin, "prompt-submit", self.payload(host, "prompt-submit"), host)
                    self.assertRegex(injected(host, "prompt-submit", result), r"\A[^\n]*한국어[^\n]*\Z", "매 턴 글은 한 줄이다")

    def test_long_words_and_paths_in_prose(self):
        host = next(h for h in HOSTS if h["host"] == "opencode")
        plugin = package(host)
        for text, expected in PROSE_CASES:
            start = time.monotonic()
            result = hook(plugin, "stop", self.payload(host, "stop", stop(text)), host)
            self.assertEqual(blocked(host, "stop", result) is not None, expected)
            self.assertLess(time.monotonic() - start, 1)
        (self.home / "harness.json").write_text('{"language":"follow"}', encoding="utf-8")
        start = time.monotonic()
        result = hook(plugin, "prompt-submit", {"session_id": "long", "prompt": "a" * 65536}, host)
        self.assertTrue(injected(host, "prompt-submit", result))
        self.assertLess(time.monotonic() - start, 1)

    def test_opencode_stop_and_cleanup(self):
        node = shutil.which("node", path=PATH)
        if not node:
            self.skipTest("node가 이 컴퓨터에 없다")
        plugin = package(next(h for h in HOSTS if h["host"] == "opencode"))
        result = subprocess.run(
            [node, ROOT / "checks" / "opencode.mjs", plugin / "index.js"],
            input=json.dumps(PROSE_CASES), capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_hook_blocks_only_when_korean_is_missing(self):
        cases = [
            ("stop", stop(KOREAN), False),
            ("stop", stop(ENGLISH), True),
            ("stop", stop(ENGLISH, already=True), False),
            # 이미 막았다는 표시를 횟수로 주는 환경도 있다. 0이 아니면 이미 막은 것이다.
            ("stop", stop(ENGLISH, already=1), False),
            ("stop", stop(ENGLISH, already=0), True),
            ("stop", stop("OK, done."), False),
            ("stop", stop(FENCED), False),
            ("stop", stop(FENCED + "\n" + ENGLISH), True),
            # 영어 문장에 한국어 낱말 몇 개가 섞인 답은 막는다. 실제로 이런 답이 한글 비율 0.01과 0.02로 나왔다.
            ("stop", stop("I fixed it. `report monthly` now shows 27 for 11월, and the snapshot job closes at KST midnight."), True),
            # 코드, 링크 주소, 경로가 많은 한국어 답은 막지 않는다. 링크 주소를 세면 한글 비율이 0.27까지 내려갔다.
            ("stop", stop("고쳤습니다. 원인은 [timeutil.py](file:///tmp/run/gogan/util/timeutil.py#L72-L74)의 `_local_midnight`였고, gogan/cli/commands_stock.py의 보정도 지웠습니다. https://example.com/docs/timezones 를 따랐습니다."), False),
            ("question-card", card("어느 쪽으로 할까요?", ("복사", "원래 폴더를 둔다")), False),
            ("question-card", card("Which one?", ("복사", "원래 폴더를 둔다")), True),
            ("question-card", card("어느 쪽으로 할까요?", ("Copy", "원래 폴더를 둔다")), True),
            ("question-card", card("어느 쪽으로 할까요?", ("복사", "Keep the folder")), True),
            ("question-card", card("어느 쪽으로 할까요?", ("복사", "")), False),
            # 선택지가 글 하나인 환경도 있다.
            ("question-card", card("어느 쪽으로 할까요?", "복사", "옮기기"), False),
            ("question-card", card("어느 쪽으로 할까요?", "복사", "Move"), True),
        ]
        for host in HOSTS:
            for mode, said, expected in cases:
                if mode not in host["hooks"]["events"]:
                    continue
                with self.subTest(host=host["host"], mode=mode, said=said):
                    reason = blocked(host, mode, hook(package(host), mode, self.payload(host, mode, said), host))
                    self.assertEqual(reason is not None, expected)
                    if expected:
                        self.assertRegex(reason, HANGUL)

    def test_hook_does_nothing_when_it_is_not_its_turn(self):
        # 막을 것이 있는 입력이어도, 조건이 안 맞거나 하위 에이전트의 대화면 아무것도 하지 않는다.
        said = {"stop": stop(ENGLISH), "question-card": card("Which one?", "Copy", "Move"), "after-edit": edit("s", "a.py")}
        for host in HOSTS:
            for mode, spec in host["hooks"]["events"].items():
                for off in offs(spec):
                    with self.subTest(host=host["host"], mode=mode, off=off):
                        result = hook(owner(host, mode), mode, self.payload(host, mode, said.get(mode), **{off: False}), host)
                        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, idle(host, mode), b""))

    def test_hook_passes_when_it_breaks(self):
        # source/의 훅 옆에는 host.json이 없다. 꾸러미가 깨진 경우와 같다.
        on = {"session_id": "s", "prompt": "/clonamic-mode on"}
        cases = [(COMMON, "session-start", {}, b""), (COMMON, "prompt-submit", {}, b""), (CODING, "prompt-submit", on, b"")]
        for host in HOSTS:
            common, coding = package(host), package(host, CODING)
            cases += [(common, "stop", b"not json", b""), (common, "question-card", {}, b""), (common, "unknown", {}, b"")]
            # 빈 입력은 고장이 아니라 조건이 안 맞는 입력인 환경도 있다. 그때는 아무것도 하지 않을 때의 출력을 낸다.
            empty = idle(host, "prompt-submit") if "prompt-submit" in host["hooks"]["events"] else b""
            cases += [(coding, "prompt-submit", b"not json", b""), (coding, "prompt-submit", {}, empty), (coding, "unknown", on, b"")]
            cases += [(coding, "after-edit", b"not json", b""), (coding, "after-edit", {"session_id": "../a", "tool_input": {"file_path": "a.py"}}, b"")]
            answer = host["hooks"].get("input", {}).get("last-answer")
            if isinstance(answer, dict):  # 마지막 답을 대화 기록 파일에서 읽는 환경인데 그 파일이 없다
                cases.append((common, "stop", {answer["transcript"]: str(self.scratch / "없는 파일")}, b""))
        for plugin, mode, payload, out in cases:
            with self.subTest(plugin=plugin, mode=mode, payload=payload):
                result = hook(plugin, mode, payload)
                self.assertEqual((result.returncode, result.stderr), (0, b""))
                # 꾸러미의 훅은 제 일을 못 했다고 알릴 수 있다. 알림을 떼면 아무것도 하지 않을 때의 출력이다.
                # 고장 난 차례에는 그 환경에서 아무것도 하지 않을 때의 출력을 내도 된다.
                found = [host for host in HOSTS if plugin.is_relative_to(DIST / host["host"])]
                if found:
                    hooked = mode in found[0]["hooks"]["events"]
                    self.assertIn(noticed(found[0], mode, result)[0], (out, idle(found[0], mode) if hooked else out))
                else:
                    self.assertEqual(result.stdout, out)

    def broken(self, host, source, mode, said=None, session="s1", copy=None, python=None):
        """꾸러미 사본(copy)의 훅을 돌려 (알림을 뺀 출력, 알림 글)을 돌려준다. 종료 코드는 0이고 표준 오류는 비어야 한다."""
        said = {"session": f"{host['host']}-{session}", **(said or {})}  # 알린 표시는 세션마다라서 환경끼리 겹치지 않게 한다
        result = hook(copy or package(host, source), mode, self.payload(host, mode, said), host, python)
        self.assertEqual((result.returncode, result.stderr.decode()), (0, ""))
        return noticed(host, mode, result)

    def copy(self, host, source):
        """꾸러미를 임시 폴더에 복사한다. 깨뜨려 볼 사본이다."""
        plugin = package(host, source)
        target = self.scratch / "dist" / host["host"] / plugin.name
        shutil.rmtree(target, ignore_errors=True)
        shutil.copytree(plugin, target)
        return target

    def test_notice_contract_sits_in_the_hosts(self):
        # 알림은 hosts/의 hooks.notice에 적은 모드에서만, 그 모양으로 나간다. 적지 않은 환경은 알림이 없다.
        for host in HOSTS:
            notice = host["hooks"].get("notice", {})
            with self.subTest(host=host["host"]):
                self.assertLessEqual(set(notice), set(host["hooks"]["events"]))
                for mode, shape in notice.items():
                    self.assertEqual(json.dumps(shape).count('"{text}"'), 1, mode)
                for source in (COMMON, CODING):
                    plugin = package(host, source)
                    meta = json.loads((source / "plugin.json").read_text(encoding="utf-8"))
                    modes = [mode for mode in meta["hooks"] if mode in host["hooks"]["events"]]
                    if not modes:
                        self.assertFalse((plugin / "notice.json").exists())
                        continue
                    written = json.loads((plugin / "notice.json").read_text(encoding="utf-8"))
                    self.assertEqual(written["plugin"], meta["name"])
                    self.assertEqual(written["modes"], modes)
                    self.assertEqual(written["notice"], {mode: notice[mode] for mode in modes if mode in notice})

    def test_healthy_hooks_send_no_notice(self):
        for host in HOSTS:
            for mode in host["hooks"]["events"]:
                with self.subTest(host=host["host"], mode=mode):
                    for source in (COMMON, CODING):
                        if mode in json.loads((source / "plugin.json").read_text(encoding="utf-8"))["hooks"]:
                            self.assertIsNone(self.broken(host, source, mode, WELL.get(mode))[1])

    def test_broken_package_is_told_once_a_session(self):
        always_on = (COMMON / "always-on.md").read_text(encoding="utf-8")
        for host in HOSTS:
            notice, events = host["hooks"].get("notice", {}), host["hooks"]["events"]
            common_modes = [mode for mode in json.loads((COMMON / "plugin.json").read_text(encoding="utf-8"))["hooks"] if mode in events]
            with self.subTest(host=host["host"], broken="choices.md"):
                # 상시 글의 대목을 바꾸는 파일이 없다. 기본값이라 지금 넣는 글은 그대로이고, 세션을 시작할 때 미리 읽어 보고 알린다.
                copy = self.copy(host, COMMON)
                (copy / "choices.md").unlink()
                first = common_modes[0]
                rest, text = self.broken(host, COMMON, first, copy=copy, session="c1")
                # 세션 시작 훅이 없는 환경은 choices.md를 쓰는 모드도 없다. 빠지는 일이 없으니 알리지 않는다.
                if first == "session-start" and first in notice:
                    self.assertRegex(text, r"clonamic 하네스\(clonamic-harness-common\).*choices\.md.*다시 설치")
                if first == "session-start" and "always-on" not in host:
                    self.assertEqual(injected(host, first, subprocess.CompletedProcess([], 0, rest, b"")), always_on)
                # 같은 세션에서는 다시 알리지 않는다. 다른 세션에서는 알린다.
                for mode in common_modes:
                    self.assertIsNone(self.broken(host, COMMON, mode, WELL.get(mode), copy=copy, session="c1")[1], mode)
                if first == "session-start" and first in notice:
                    self.assertIsNotNone(self.broken(host, COMMON, first, copy=copy, session="c2")[1])
                else:
                    self.assertIsNone(text)
            for source in (COMMON, CODING):
                modes = [mode for mode in json.loads((source / "plugin.json").read_text(encoding="utf-8"))["hooks"] if mode in events]
                if not modes:
                    continue
                with self.subTest(host=host["host"], plugin=source.name, broken="host.json"):
                    # 환경과의 약속이 깨졌다. 제 일은 못 하지만 알림의 약속(notice.json)으로 알린다. 알림이 없는 모드는 아무것도 내지 않는다.
                    copy = self.copy(host, source)
                    (copy / "host.json").write_text("{깨진", encoding="utf-8")
                    for mode in modes:
                        session = f"h-{source.name}-{mode}"
                        rest, text = self.broken(host, source, mode, copy=copy, session=session)
                        self.assertIn(rest, (b"", idle(host, mode)), mode)
                        if mode in notice:
                            self.assertRegex(text, r"clonamic 하네스\(clonamic-harness-\w+\).*host\.json.*다시 설치", mode)
                            self.assertIsNone(self.broken(host, source, mode, copy=copy, session=session)[1], mode)
                        else:
                            self.assertIsNone(text, mode)
            with self.subTest(host=host["host"], broken="harness.json"):
                # 설정 파일이 깨졌다. 기본값으로 돌고, 그렇게 돌았다고 한 번 알린다.
                (self.home / "harness.json").write_text("{깨진", encoding="utf-8")
                told = [mode for mode in common_modes if mode in notice]
                said = {"stop": stop(KOREAN), "question-card": card("어느 쪽?", "복사"), "prompt-submit": {"prompt": "안녕"}}
                texts = [self.broken(host, COMMON, mode, said.get(mode), session="b1")[1] for mode in common_modes]
                if told:
                    self.assertRegex(texts[common_modes.index(told[0])], r"clonamic 하네스\(clonamic-harness-common\).*기본값.*harness\.json")
                self.assertEqual(sum(text is not None for text in texts), 1 if told else 0, texts)
                # 끝 검사는 기본값(한국어)으로 돈다.
                if "stop" in events:
                    reason = blocked(host, "stop", hook(package(host), "stop", self.payload(host, "stop", stop(ENGLISH)), host))
                    self.assertIsNotNone(reason)
                (self.home / "harness.json").write_text('{"language": "en"}', encoding="utf-8")
                if told:
                    text = self.broken(host, COMMON, told[0], said.get(told[0]), session="b2")[1]
                    self.assertRegex(text, r"language.*en.*기본값")
                (self.home / "harness.json").unlink()
            coding = [mode for mode in json.loads((CODING / "plugin.json").read_text(encoding="utf-8"))["hooks"] if mode in events]
            if "prompt-submit" in coding:
                with self.subTest(host=host["host"], broken="INDEX.md"):
                    copy = self.copy(host, CODING)
                    (copy / "INDEX.md").unlink()
                    text = self.broken(host, CODING, "prompt-submit", {"prompt": "안녕"}, copy=copy, session="i1")[1]
                    if "prompt-submit" in notice:
                        self.assertRegex(text, r"clonamic 하네스\(clonamic-harness-coding\).*INDEX\.md")

    def test_low_python_is_told_before_anything_else(self):
        # 버전 비교는 단위로 본다. 하한보다 낮은 판만 낮다.
        hooks = load(ROOT / "source" / "shared" / "hooks" / "host.py")
        self.assertEqual(hooks.LOWEST, PYTHON_LOWEST)
        for version, low in (((3, 8, 18), True), ((3, 6, 0), True), ((2, 7), True), ((3, 9, 0), False), ((3, 15, 2), False), ((4, 0), False)):
            self.assertEqual(hooks.too_old(version), low, version)
        # 낮은 파이썬에서도 알림까지 닿으려면 훅 파일이 옛 문법으로 읽혀야 한다. 3.7의 문법으로 읽어 본다.
        import ast
        for path in [COMMON / "hooks" / "hook.py", CODING / "hooks" / "hook.py", ROOT / "source" / "shared" / "hooks" / "host.py"]:
            ast.parse(path.read_text(encoding="utf-8"), feature_version=(3, 7))
        # 실제 훅을 판 번호만 낮춰 돌린다. 제 일은 하지 않고 알림만 낸다.
        fake = "import runpy, sys; sys.version_info = (3, 8, 18, 'final', 0); sys.argv = sys.argv[1:]; runpy.run_path(sys.argv[0], run_name='__main__')"
        for host in HOSTS:
            notice = host["hooks"].get("notice", {})
            for mode in [mode for mode in ("session-start", "stop") if mode in host["hooks"]["events"]]:
                with self.subTest(host=host["host"], mode=mode):
                    plugin = package(host)
                    payload = json.dumps(self.payload(host, mode, {"session": f"old-{host['host']}-{mode}", **(stop(ENGLISH) if mode == "stop" else {})})).encode()
                    result = subprocess.run([sys.executable, "-c", fake, str(plugin / "hooks" / "hook.py"), mode], input=payload, capture_output=True, timeout=30, cwd=plugin)
                    self.assertEqual((result.returncode, result.stderr.decode()), (0, ""))
                    rest, text = noticed(host, mode, result)
                    self.assertEqual(rest, idle(host, mode))
                    if mode in notice:
                        self.assertRegex(text, r"파이썬 3\.8.*3\.9 이상")

    def test_mode_turns_on_only_by_the_users_command_and_only_for_that_session(self):
        for host in HOSTS:
            plugin, spec = package(host, CODING), host["hooks"]["events"].get("prompt-submit")
            if spec is None:
                continue  # 사용자의 글을 훅으로 받지 못하는 환경이다. 켤 길이 없고, 이 꾸러미에는 훅 설정도 없다
            sessions = self.home / "harness" / "sessions"

            def turn(session, prompt, **how):
                payload = self.payload(host, "prompt-submit", {"session": session, "prompt": prompt}, **how)
                return hook(plugin, "prompt-submit", payload, host)

            def say(session, prompt):
                return injected(host, "prompt-submit", turn(session, prompt))

            on = rf"\Aclonamic-mode: 켜짐 · 등급 {{}} · 색인 {re.escape(str(plugin / 'INDEX.md'))}"
            self.assertTrue((plugin / "INDEX.md").is_file())
            # 새 세션은 꺼져 있고, 꺼져 있으면 아무것도 넣지 않는다.
            self.assertIsNone(say("a", "버그 하나 고쳐 줘"))
            self.assertEqual(say("a", "/clonamic-mode"), "clonamic-mode: 꺼짐")
            # AI에게 켜 달라고 해도 켜지지 않고, 사용자가 쳐야 한다는 줄이 들어간다.
            self.assertRegex(say("a", "clonamic-mode를 켜 줘"), r'\Aclonamic-mode: 꺼짐\. .*"clonamic-mode on"이나 .*직접 쳐야')
            self.assertRegex(say("a", "clonamic-mode on 하면 뭐가 달라져?"), r"\Aclonamic-mode: 꺼짐 · 낱말을 읽지 못해")
            self.assertEqual(files(self.home), [])
            # 켜면 그 턴과 다음 턴에 상태 줄이 들어간다. 다른 세션은 그대로다.
            read_first = r" · 색인의 내용이 지금 대화에 보이지 않으면 먼저 읽는다\.\Z"
            self.assertRegex(say("a", "/clonamic-mode on"), on.format("기본값") + read_first)
            self.assertRegex(say("a", "버그 하나 고쳐 줘"), on.format("기본값") + read_first)
            self.assertIsNone(say("b", "버그 하나 고쳐 줘"))
            self.assertEqual(say("b", "clonamic-mode"), "clonamic-mode: 꺼짐")
            # 등급 낱말은 세션 등급이 된다. 플러그인 이름을 붙여도, 앞의 기호가 /든 $든 없든, 대문자여도 읽는다.
            self.assertRegex(say("a", f"/{plugin.name}:clonamic-mode on high"), on.format("harness-high"))
            self.assertRegex(say("a", f"${plugin.name}:clonamic-mode on max"), on.format("harness-max"))
            self.assertRegex(say("a", "$clonamic-mode on high"), on.format("harness-high"))
            self.assertRegex(say("a", "clonamic-mode HARNESS-LITE\n"), on.format("harness-lite"))
            self.assertRegex(say("a", "/clonamic-mode off max"), on.format("harness-lite") + " · 낱말을 읽지 못해")
            self.assertRegex(say("a", "/clonamic-mode on"), on.format("기본값"))
            self.assertRegex(say("a", "/clonamic-mode-setting"), on.format("기본값") + " · ")
            self.assertEqual(files(sessions), ["a.json"])
            # 끄면 그 턴에만 알리고, 다음 턴부터는 아무것도 넣지 않는다. 상태 파일도 남지 않는다.
            self.assertEqual(say("a", "/clonamic-mode off"), "clonamic-mode: 꺼짐")
            self.assertIsNone(say("a", "버그 하나 고쳐 줘"))
            self.assertEqual(files(self.home), [])
            # 세션 id가 파일 이름으로 못 쓸 글자면 켜지 않는다. 제 일을 못 했다는 알림만 한 번 붙는다.
            self.assertEqual(noticed(host, "prompt-submit", turn("../a", "/clonamic-mode on"))[0], idle(host, "prompt-submit"))
            self.assertEqual([name for name in files(self.home) if not name.endswith(".warned")], [])
            shutil.rmtree(self.home / "harness")
            # 조건이 안 맞는 입력과 하위 에이전트의 대화에서는 명령이 와도 켜지 않는다.
            for off in offs(spec):
                result = turn("c", "/clonamic-mode on", **{off: False})
                self.assertEqual((result.returncode, result.stdout), (0, idle(host, "prompt-submit")), off)
                self.assertEqual(files(self.home), [], off)
            # 오래 쓰이지 않은 세션의 상태는 다른 세션이 켤 때 지운다. 쓰이는 세션은 읽을 때마다 새로 찍힌다.
            for name in ("old", "used"):
                say(name, "/clonamic-mode on")
                long_ago = time.time() - 31 * 24 * 3600
                os.utime(sessions / f"{name}.json", (long_ago, long_ago))
            say("used", "버그 하나 고쳐 줘")
            say("new", "/clonamic-mode on")
            self.assertEqual(files(sessions), ["new.json", "used.json"])
            shutil.rmtree(self.home)
            self.home.mkdir()

    def test_mode_turns_on_and_takes_the_request_under_the_command_line(self):
        ask = "config.py의 값을 1000으로 올려 줘.\n테스트도 돌려 줘."
        for host in HOSTS:
            plugin, spec = package(host, CODING), host["hooks"]["events"].get("prompt-submit")
            if spec is None:
                continue  # 사용자의 글을 훅으로 받지 못하는 환경이다. 켤 길이 없다
            sessions = self.home / "harness" / "sessions"

            def turn(session, prompt, **how):
                payload = self.payload(host, "prompt-submit", {"session": session, "prompt": prompt}, **how)
                return hook(plugin, "prompt-submit", payload, host)

            def say(session, prompt):
                return injected(host, "prompt-submit", turn(session, prompt))

            on = rf"\Aclonamic-mode: 켜짐 · 등급 {{}} · 색인 {re.escape(str(plugin / 'INDEX.md'))}"
            read_first = r" · 색인의 내용이 지금 대화에 보이지 않으면 먼저 읽는다\."
            request = read_first + r" 명령 줄 아래의 글은 사용자의 요청이다\. 색인을 먼저 다 읽고, 그 뒤에 새로 받은 요청처럼 다룬다\. [^\n]*\Z"
            # 첫 줄이 켜는 명령이고 그 아래에 글이 있으면 켠다. 상태 줄은 한 줄이고, 아래의 글이 요청이라고 알린다.
            # 앞의 기호, 플러그인 이름, 등급, 대문자는 명령만 칠 때와 똑같이 읽는다. 줄 사이가 비어도, 줄 끝이 \r\n이어도 된다.
            commands = [
                ("/clonamic-mode on", None),
                ("clonamic-mode on high", "high"),
                (f"${plugin.name}:clonamic-mode max", "max"),
                (f"/{plugin.name}:clonamic-mode ON harness-lite", "lite"),
                ("  $clonamic-mode on std  ", "std"),
            ]
            for number, (command, grade) in enumerate(commands):
                for gap in ("\n", "\r\n", "\n\n  "):
                    with self.subTest(host=host["host"], command=command, gap=gap):
                        text = say(f"one-{number}", command + gap + ask)
                        self.assertRegex(text, on.format(f"harness-{grade}" if grade else "기본값") + request)
                        self.assertEqual(json.loads((sessions / f"one-{number}.json").read_bytes()), {"grade": grade})
                        shutil.rmtree(sessions)
            # 요청은 그 턴에만 알린다. 다음 턴의 상태 줄은 여느 턴과 같다.
            say("a", "/clonamic-mode on\n" + ask)
            self.assertRegex(say("a", "이어서 README도 고쳐 줘"), on.format("기본값") + read_first + r"\Z")
            # 켜진 세션에서 다시 치면 등급을 바꾸고 아래의 글을 요청으로 넘긴다.
            self.assertRegex(say("a", "/clonamic-mode on max\n" + ask), on.format("harness-max") + request)
            # 아래에 글이 없으면 명령만 친 것이다. 요청 문장을 붙이지 않는다.
            self.assertRegex(say("a", "/clonamic-mode on\n \n"), on.format("기본값") + read_first + r"\Z")
            say("a", "/clonamic-mode off")
            self.assertEqual(files(self.home), [])
            # 켜는 명령이 첫 줄을 혼자 차지할 때만 켠다. 아래의 경우는 모두 바꾸지 않는다.
            unread = r"\Aclonamic-mode: 꺼짐 · 낱말을 읽지 못해"
            for prompt in (
                "/clonamic-mode on 그리고 " + ask,  # 같은 줄에 말이 붙었다
                "/clonamic-mode on 하면 뭐가 달라져?\n" + ask,
                "/clonamic-mode\n" + ask,  # 상태를 묻는 줄이다
                "/clonamic-mode off\n" + ask,  # 끄면서 시키는 글은 받지 않는다
                "/clonamic-mode on high max\n" + ask,  # 등급이 둘이다
                "/clonamic-mode on\noff",  # 아래의 글이 명령 낱말뿐이면 요청이 아니다
            ):
                with self.subTest(host=host["host"], prompt=prompt):
                    self.assertRegex(say("b", prompt), unread)
                    self.assertEqual(files(self.home), [])
            # 명령이 첫 줄이 아니면 명령이 아니라 이름을 말한 글이다.
            self.assertRegex(say("b", ask + "\n/clonamic-mode on"), r"\Aclonamic-mode: 꺼짐\. .*직접 쳐야")
            self.assertEqual(files(self.home), [])
            # 낱말이 두 줄에 나뉘어도 글 전체가 명령이면 예전처럼 읽는다.
            self.assertRegex(say("b", "/clonamic-mode on\nhigh"), on.format("harness-high") + read_first + r"\Z")
            say("b", "/clonamic-mode off")
            # 조건이 안 맞는 입력과 하위 에이전트의 대화에서는 요청이 붙어 있어도 켜지 않는다.
            for off in offs(spec):
                result = turn("c", "/clonamic-mode on\n" + ask, **{off: False})
                self.assertEqual((result.returncode, result.stdout), (0, idle(host, "prompt-submit")), off)
                self.assertEqual(files(self.home), [], off)

    def test_notice_comes_once_when_off_and_code_changed(self):
        # 꺼진 세션에서 문서가 아닌 파일을 처음 고칠 때만 알리라는 글을 넣는다. 고친 파일의 경로는 도구의 두 모양에서 다 읽는다.
        ran = 0
        for host in HOSTS:
            if "after-edit" not in host["hooks"]["events"]:
                continue  # 이 환경은 도구 뒤 훅으로 글을 넣지 못하거나, 켤 길이 없다. 꾸러미에 걸지 않는다
            plugin, sessions = package(host, CODING), self.home / "harness" / "sessions"
            self.assertEqual(owner(host, "after-edit"), plugin)

            def after(said, **how):
                return injected(host, "after-edit", hook(plugin, "after-edit", self.payload(host, "after-edit", said, **how), host))

            def turn_on(session):
                payload = self.payload(host, "prompt-submit", {"session": session, "prompt": "/clonamic-mode on"})
                self.assertIsNotNone(injected(host, "prompt-submit", hook(plugin, "prompt-submit", payload, host)))

            for patch in (False, True):
                with self.subTest(host=host["host"], patch=patch):
                    # 문서만 고치면 넣지 않고, 표시도 남기지 않는다. 확장자는 대소문자를 가리지 않는다.
                    for doc in ("README.md", "notes.TXT", "guide.rst", "book.adoc"):
                        self.assertIsNone(after(edit("off", doc, patch=patch)), doc)
                    self.assertEqual(files(self.home), [])
                    # 꺼진 세션에서 코드를 처음 고치면 넣는다. 사용자에게 보일 한 줄이 그대로 들어 있다.
                    text = after(edit("off", "src/app.py", patch=patch))
                    self.assertIn("코딩 하네스(clonamic-mode)는 꺼져 있습니다. 켜려면 clonamic-mode on을 쳐 주세요.", text)
                    self.assertTrue(text.startswith("clonamic-mode is off"), text)
                    self.assertEqual(files(sessions), ["off.notified"])
                    # 두 번째부터는 넣지 않는다. 문서와 코드를 함께 고친 패치도 코드를 고친 것이다.
                    self.assertIsNone(after(edit("off", "src/app.py", patch=patch)))
                    if patch:
                        self.assertIsNotNone(after(edit("mixed", "README.md", "src/app.py", patch=True)))
                    # 켜진 세션에는 넣지 않는다. 켜짐 상태 파일과 알린 표시는 이름이 겹치지 않는다.
                    turn_on("on")
                    self.assertIsNone(after(edit("on", "src/app.py", patch=patch)))
                    self.assertNotIn("on.notified", files(sessions))
                    # 하위 에이전트의 도구 호출에는 넣지 않고, 표시도 남기지 않는다.
                    for off in offs(host["hooks"]["events"]["after-edit"]):
                        self.assertIsNone(after(edit("sub", "src/app.py", patch=patch), **{off: False}), off)
                    self.assertNotIn("sub.notified", files(sessions))
                    # 맡겨진 세션(첫 줄이 worker.md를 읽으라는 세션)에는 꺼짐 알림을 넣지 않는다. 그 세션은 worker.md로 규칙이 걸려 있다.
                    # 그 첫 턴에는 의도 줄을 쓰지 않는 맡겨진 일이라는 줄을 넣는다.
                    for first in ("Read /a b/worker.md before anything else.", "Read /a b/worker.md and /a b/playbooks/bug-fix.md before anything else."):
                        payload = self.payload(host, "prompt-submit", {"session": "worker", "prompt": first + "\n\n고쳐 줘"})
                        self.assertIn("다른 에이전트가 맡긴 일", injected(host, "prompt-submit", hook(plugin, "prompt-submit", payload, host)) or "", first)
                        self.assertIsNone(after(edit("worker", "src/app.py", patch=patch)), first)
                    # 맡기는 도구가 그 줄 앞에 제 머리 글을 붙여도 알아본다. 그 줄이 어느 줄이든 줄의 처음에 있으면 된다.
                    header = "You are a dispatched worker.\nTask: <id>\n\n# Report when done:\n  tool send --type done --task <id>\n\n=== TASK ===\n"
                    for first in ("Read /a b/worker.md before anything else.", "  Read /a b/worker.md and /a b/playbooks/eval.md before anything else."):
                        payload = self.payload(host, "prompt-submit", {"session": "headed", "prompt": header + first + "\n\n고쳐 줘"})
                        self.assertIn("다른 에이전트가 맡긴 일", injected(host, "prompt-submit", hook(plugin, "prompt-submit", payload, host)) or "", first)
                        self.assertIsNone(after(edit("headed", "src/app.py", patch=patch)), first)
                    # 줄 가운데에 인용한 것은 맡겨진 세션이 아니다. 꺼짐 알림도 그대로 받는다.
                    for quoted in ("worker.md를 읽고 고쳐 줘", "킥오프에 `Read /a b/worker.md before anything else.`라고 쓰면 돼?", "첫 줄은 Read /a b/worker.md before anything else. 이렇게 써."):
                        payload = self.payload(host, "prompt-submit", {"session": "plain", "prompt": quoted})
                        self.assertIsNone(injected(host, "prompt-submit", hook(plugin, "prompt-submit", payload, host)), quoted)
                    self.assertNotIn("worker.json", files(sessions))
                    self.assertIsNotNone(after(edit("plain", "src/app.py", patch=patch)))
                    # 고친 파일을 읽을 수 없는 입력에는 넣지 않는다.
                    self.assertIsNone(after({"session": "blank", "tool-input": {}}))
                    shutil.rmtree(self.home)
                    self.home.mkdir()
                    ran += 1
            # 알린 표시도 낡은 상태처럼 다른 세션이 켤 때나 다른 세션에 알릴 때 지운다.
            with self.subTest(host=host["host"], tidy=True):
                after(edit("old", "a.py"))
                after(edit("kept", "a.py"))
                long_ago = time.time() - 31 * 24 * 3600
                os.utime(sessions / "old.notified", (long_ago, long_ago))
                after(edit("new", "a.py"))
                self.assertEqual(files(sessions), ["kept.notified", "new.notified"])
                os.utime(sessions / "kept.notified", (long_ago, long_ago))
                turn_on("later")
                self.assertEqual(files(sessions), ["later.json", "new.notified"])
                shutil.rmtree(self.home)
                self.home.mkdir()
        if not ran:
            self.skipTest("도구 뒤 훅을 거는 환경이 없다")

    def choices(self):
        """choices.md를 {묶음의 열쇠들: {값들: {"상시 글": 대목, "매 턴": 한 줄}}}로 읽는다. 훅과 따로 읽는다."""
        text = (COMMON / "choices.md").read_text(encoding="utf-8")
        groups = {}
        for head, body in re.findall(r"^## ([^\n]+)\n(.*?)(?=^## |\Z)", text, re.M | re.S):
            when = dict(word.split("=") for word in head.split())
            pieces = dict(re.findall(r"^(상시 글|매 턴):\n\n~~~~text\n(.*?)\n~~~~$", body, re.M | re.S))
            groups.setdefault(tuple(when), {})[tuple(when.values())] = pieces
        return groups

    def combinations(self):
        """설정 열쇠마다 쓸 수 있는 값의 모든 조합. 첫 조합이 기본값이다."""
        values = HOME.CHOICES
        return [dict(zip(values, combo)) for combo in itertools.product(*values.values())]

    def test_choices_cover_every_value_and_anchor_in_the_always_on(self):
        always_on = (COMMON / "always-on.md").read_text(encoding="utf-8")
        groups = self.choices()
        self.assertEqual(sorted(key for keys in groups for key in keys), sorted(HOME.CHOICES), "열쇠마다 묶음 하나에 든다")
        for keys, sections in groups.items():
            with self.subTest(keys=keys):
                # 묶음마다 값의 모든 조합이 하나씩 있다. 기본값의 대목은 상시 글에 한 번만 있다.
                self.assertEqual(sorted(sections), sorted(itertools.product(*(HOME.CHOICES[key] for key in keys))))
                default = sections[tuple(HOME.DEFAULTS[key] for key in keys)]
                self.assertEqual(always_on.count(default["상시 글"]), 1, "기본값의 대목이 상시 글과 다르다")
                for values, pieces in sections.items():
                    self.assertIn("상시 글", pieces, values)
                    self.assertEqual("매 턴" in pieces, "language" in keys, values)
                    if "매 턴" in pieces:
                        self.assertNotIn("\n", pieces["매 턴"], "매 턴 글은 한 줄이다")
        turn = groups[("language", "tone")]
        self.assertEqual(turn[("ko", "polite")]["매 턴"], "답은 한국어 존댓말로 쓴다.")
        # 2026-12-09에 sonnet 20번 중 20번으로 잰 문장이다. 바꾸려면 다시 잰다.
        self.assertEqual(turn[("ko", "follow")]["매 턴"], "답은 한국어로 쓴다. 사용자가 반말이면 반말로 답한다.")
        # language가 follow인 두 조합의 한 줄은 재지 않은 임시값이라 문장을 못 박지 않는다. 후보는 choices.md의 그 절에 있다.

    def test_settings_choose_the_always_on_and_the_turn_line(self):
        source = (COMMON / "always-on.md").read_text(encoding="utf-8")
        groups = self.choices()
        file = self.home / "harness.json"
        for host in HOSTS:
            events, plugin = host["hooks"]["events"], package(host)
            for chosen in self.combinations():
                with self.subTest(host=host["host"], chosen=chosen):
                    # 기본값은 파일이 없을 때, 기본값을 적었을 때, 파일을 읽지 못할 때가 모두 같다.
                    saved = [chosen] if chosen != HOME.DEFAULTS else [None, chosen, "{깨진 파일", {"language": "en", "tone": 3, "confirm": ["off"]}]
                    for data in saved:
                        file.unlink(missing_ok=True)
                        if data is not None:
                            file.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
                        want, swaps, line = source, [], None
                        for keys, sections in groups.items():
                            pick = sections[tuple(chosen[key] for key in keys)]
                            default = sections[tuple(HOME.DEFAULTS[key] for key in keys)]
                            if pick is not default:
                                swaps.append((default["상시 글"], pick["상시 글"]))
                                want = want.replace(default["상시 글"], pick["상시 글"])
                            line = pick.get("매 턴", line)
                        self.assertLessEqual(len(want), ALWAYS_ON_LIMIT)
                        self.assertLessEqual(len(want.encode("utf-8")), ALWAYS_ON_BYTES)
                        if "session-start" in events:
                            # 파일을 읽지 못했거나 못 쓰는 값이 있으면 기본값으로 돌았다는 알림이 붙을 수 있다. 알림을 떼고 본다.
                            result = hook(plugin, "session-start", self.payload(host, "session-start"), host)
                            rest, text = noticed(host, "session-start", result)
                            if data is None or data == chosen:
                                self.assertIsNone(text)
                            got = injected(host, "session-start", subprocess.CompletedProcess([], 0, rest, b""))
                            if "always-on" not in host:
                                self.assertEqual(got, want)
                                if chosen == HOME.DEFAULTS:
                                    self.assertEqual(got.encode("utf-8"), source.encode("utf-8"), "기본값의 상시 글은 바이트까지 같다")
                            elif not swaps:
                                self.assertIsNone(got)
                            else:
                                # 규칙 파일은 그대로이고, 바뀐 대목만 원래 대목과 함께 알린다.
                                self.assertTrue(got.startswith("# clonamic 하네스 설정\n"), got)
                                for old, new in swaps:
                                    self.assertIn(f"원래 대목:\n\n~~~~text\n{old}\n~~~~\n\n바뀐 대목:\n\n~~~~text\n{new}\n~~~~", got)
                        if "prompt-submit" in events:
                            result = hook(package(host), "prompt-submit", self.payload(host, "prompt-submit", {"prompt": "고쳐 줘"}), host)
                            got = injected(host, "prompt-submit", subprocess.CompletedProcess([], 0, noticed(host, "prompt-submit", result)[0], b""))
                            self.assertEqual(got, line)
            file.unlink(missing_ok=True)

    def test_language_follow_picks_the_turn_line_by_what_the_user_wrote(self):
        # language가 follow면 매 턴 훅이 사용자가 방금 쓴 글의 글자를 세어 한 줄을 고른다. 코드, 경로, 점이나 밑줄로 이은 이름은 빼고 센다.
        # 다른 값에서는 사용자의 글이 무엇이든 그 절의 한 줄 그대로다.
        text = (COMMON / "choices.md").read_text(encoding="utf-8")
        lines = {}
        for head, body in re.findall(r"^## ([^\n]+)\n(.*?)(?=^## |\Z)", text, re.M | re.S):
            found = dict(re.findall(r"^(매 턴(?:\([^)\n]+\))?):\n\n~~~~text\n(.*?)\n~~~~$", body, re.M | re.S))
            if found:
                lines[tuple(sorted(dict(word.split("=") for word in head.split()).items()))] = found
        said = {
            "이 프로젝트 뭐 하는 건지 두세 문장으로 알려 줘.": "매 턴",
            "고쳐 줘": "매 턴",
            "응": "매 턴",
            "ledger.py의 by_category가 뭘 돌려주는지 작은 예로 보여 줘.": "매 턴",
            "이 PR 설명 English로 써 줘": "매 턴",
            "What does by_category in ledger.py return? Show me a tiny example.": "매 턴(영어)",
            "Fix the typo in `합계` please.": "매 턴(영어)",
            "このプロジェクトは何をしますか": "매 턴(그 밖)",
            "Que fait ce projet ?": "매 턴(그 밖)",
            "ok": "매 턴(그 밖)",
            "```\nprint(1)\n```": "매 턴(그 밖)",
            # 다른 라틴 글자 언어. 영어와 겹치는 짧은 낱말(was, is, me, a, in, to, for)이 있어도 영어로 보지 않는다.
            "Was ist das für ein Projekt?": "매 턴(그 밖)",
            "Peux-tu me montrer un exemple ?": "매 턴(그 밖)",
            "Dame a mí un ejemplo pequeño.": "매 턴(그 밖)",
            "Wat is dit project?": "매 턴(그 밖)",
            "Puoi mostrarmi il file in questa cartella?": "매 턴(그 밖)",
            "Co to jest?": "매 턴(그 밖)",
            "Hva er dette for noe?": "매 턴(그 밖)",
            "¿Has visto el archivo de configuración?": "매 턴(그 밖)",
            "Has visto esto?": "매 턴(그 밖)",
            "Jeg har en have bag huset": "매 턴(그 밖)",
            "Can you explain how it works?": "매 턴(영어)",
            "What does this do?": "매 턴(영어)",
            "Fix the bug": "매 턴(영어)",
            "commit and push": "매 턴(영어)",
        }
        file = self.home / "harness.json"
        for host in HOSTS:
            if "prompt-submit" not in host["hooks"]["events"]:
                continue
            for chosen in self.combinations():
                file.write_text(json.dumps(chosen), encoding="utf-8")
                pick = lines[(("language", chosen["language"]), ("tone", chosen["tone"]))]
                for prompt, name in said.items():
                    with self.subTest(host=host["host"], chosen=chosen, prompt=prompt):
                        result = hook(package(host), "prompt-submit", self.payload(host, "prompt-submit", {"prompt": prompt}), host)
                        got = injected(host, "prompt-submit", subprocess.CompletedProcess([], 0, noticed(host, "prompt-submit", result)[0], b""))
                        self.assertEqual(got, pick[name if chosen["language"] == "follow" else "매 턴"])
        file.unlink(missing_ok=True)

    def test_end_checks_run_only_when_answers_are_korean(self):
        file = self.home / "harness.json"
        said = {"stop": stop(ENGLISH), "question-card": card("Which one?", ("Copy", "Keep the folder"))}
        for host in HOSTS:
            for chosen in self.combinations():
                file.write_text(json.dumps(chosen), encoding="utf-8")
                for mode, given in said.items():
                    if mode not in host["hooks"]["events"]:
                        continue
                    with self.subTest(host=host["host"], chosen=chosen, mode=mode):
                        reason = blocked(host, mode, hook(package(host), mode, self.payload(host, mode, given), host))
                        self.assertEqual(reason is not None, chosen["language"] == "ko")

    def test_end_check_lets_a_turn_that_asked_for_another_language_pass(self):
        # 사용자의 글이 다른 언어의 답을 직접 청하면 매 턴 훅이 표시를 남기고, 그 턴의 끝 검사는 표시를 지우고 막지 않는다.
        # 낱말을 놓친 턴, 다음 턴, 매 턴 훅이 없는 환경은 예전처럼 영어 답을 한 번 막는다.
        asked = ("total()이 뭘 하는지 한 문장으로, 영어로만 답해 줘.", "이 변경의 PR 설명을 영어로 써 줘.", "커밋 메시지는 English로 써 줘.", "Summarize it in English, please.")
        missed = ("total()이 뭘 하는지 한 문장으로 답해 줘.", "`영어로` 라는 글자가 든 줄을 찾아 줘.", "영어 단어 하나만 알려 줘.")
        sessions = self.home / "harness" / "sessions"
        for host in HOSTS:
            events, plugin = host["hooks"]["events"], package(host)
            if "stop" not in events:
                continue

            def say(prompt):
                if "prompt-submit" in events:
                    hook(plugin, "prompt-submit", self.payload(host, "prompt-submit", {"session": "s", "prompt": prompt}), host)

            def stopped():
                return blocked(host, "stop", hook(plugin, "stop", self.payload(host, "stop", {**stop(ENGLISH), "session": "s"}), host))

            with self.subTest(host=host["host"]):
                for prompt in asked:
                    say(prompt)
                    if "prompt-submit" in events:
                        self.assertIsNone(stopped(), prompt)
                        self.assertEqual(list(sessions.glob("*.asked-other-language")), [], "끝 검사가 표시를 지운다")
                    else:
                        self.assertIsNotNone(stopped(), prompt)
                    # 다음 턴은 다시 막는다. 청한 턴에 끝 검사가 돌지 않았어도 다음 턴의 매 턴 훅이 표시를 지운다.
                    say(prompt)
                    say("이어서 요약해 줘.")
                    self.assertIsNotNone(stopped(), prompt)
                for prompt in missed:
                    say(prompt)
                    self.assertIsNotNone(stopped(), prompt)
                shutil.rmtree(self.home)
                self.home.mkdir()

    def test_personal_rules_follow_the_always_on(self):
        source = (COMMON / "always-on.md").read_text(encoding="utf-8")
        rules = self.home / "agent_config.md"
        head = f"# 사용자의 개인 규칙\n\n아래는 사용자가 `{rules}`에 적어 둔 개인 규칙이다. 사용자의 지시와 똑같이 따른다."
        mine = "# 내 규칙\n\n- 답의 맨 끝에 귤 이모지를 붙인다.\n"
        for host in HOSTS:
            if "session-start" not in host["hooks"]["events"]:
                continue  # 세션을 시작할 때 글을 넣을 길이 없는 환경이다
            plugin = package(host)
            base = "" if "always-on" in host else source

            def start():
                return injected(host, "session-start", hook(plugin, "session-start", self.payload(host, "session-start"), host))

            def size(text):
                unit, most = next(iter(host["hooks"].get("inject-limit", {"bytes": 10000}).items()))
                return (len(text.encode("utf-8")) if unit == "bytes" else len(text)), most

            with self.subTest(host=host["host"]):
                # 없거나 비었거나 읽지 못하면 아무것도 붙이지 않는다.
                for body in (None, "", "  \n", b"\xff\xfe\x00", "dir"):
                    rules.unlink(missing_ok=True)
                    shutil.rmtree(rules, ignore_errors=True)
                    if body == "dir":
                        rules.mkdir()
                    elif isinstance(body, bytes):
                        rules.write_bytes(body)
                    elif body is not None:
                        rules.write_text(body, encoding="utf-8")
                    self.assertEqual(start(), base or None, repr(body))
                shutil.rmtree(rules)
                # 있으면 상시 글 뒤에 머리 줄과 함께 붙인다. 파일의 앞뒤 빈 줄은 뺀다.
                rules.write_text("\n" + mine, encoding="utf-8")
                want = f"{head}\n\n{mine.strip()}"
                self.assertEqual(start(), f"{base.rstrip()}\n\n{want}" if base else want)
                # 길면 상한(8,000자)과 이 환경의 한도 가운데 작은 쪽까지 넣고, 잘렸다는 줄을 붙인다.
                for long in ("가" * 30000, "a" * 30000):
                    rules.write_text(long, encoding="utf-8")
                    got = start()
                    used, most = size(got)
                    self.assertLessEqual(used, most)
                    kept = re.fullmatch(r"(.+)\n\n\(파일이 길어 앞의 (\d+)자까지만 넣었다\. 나머지는 이 파일에 있다\.\)", got.partition(head + "\n\n")[2], re.S)
                    self.assertTrue(kept, got[-200:])
                    self.assertEqual(kept[1], long[: int(kept[2])])
                    self.assertLessEqual(int(kept[2]), HOME.PERSONAL_MAX)
                    self.assertGreater(int(kept[2]), 1000, "자리가 있는데 너무 많이 잘랐다")
                    if base:
                        self.assertTrue(got.startswith(base.rstrip() + "\n\n# 사용자의 개인 규칙"))
                rules.unlink()

    def test_personal_coding_rules_come_when_the_mode_turns_on(self):
        rules = self.home / "agent_coding.md"
        mine = "# 내 코딩 규칙\n\n- 테스트 이름은 한국어로 짓는다."
        for host in HOSTS:
            plugin, spec = package(host, CODING), host["hooks"]["events"].get("prompt-submit")
            if spec is None:
                continue  # 사용자의 글을 훅으로 받지 못하는 환경이다

            def say(session, prompt):
                payload = self.payload(host, "prompt-submit", {"session": session, "prompt": prompt})
                return injected(host, "prompt-submit", hook(plugin, "prompt-submit", payload, host))

            index = re.escape(str(plugin / "INDEX.md"))
            with self.subTest(host=host["host"]):
                rules.write_text(mine + "\n", encoding="utf-8")
                block = f"# 사용자의 개인 코딩 규칙\n\n아래는 사용자가 `{rules}`에 적어 둔 코딩 규칙이다. 코딩 하네스로 일하는 동안 사용자의 지시와 똑같이 따른다.\n\n{mine}"
                status = rf"\Aclonamic-mode: 켜짐 · 등급 기본값 · 색인 {index} · 개인 코딩 규칙 {re.escape(str(rules))} · 색인과 개인 코딩 규칙의 내용이 지금 대화에 보이지 않으면 먼저 읽는다\."
                # 꺼져 있으면 넣지 않는다. 켜는 턴에는 상태 줄 뒤에 붙인다.
                self.assertIsNone(say("a", "버그 하나 고쳐 줘"))
                got = say("a", "/clonamic-mode on")
                self.assertRegex(got, status + r"\n\n")
                self.assertTrue(got.endswith("\n\n" + block), got)
                # 켜져 있는 동안의 턴에는 글은 넣지 않고 파일의 경로를 적는다. 요약 뒤에 대화에서 사라졌으면 다시 읽는다.
                self.assertRegex(say("a", "이어서 해 줘"), status + r"\Z")
                # 요청이 딸린 켜는 명령도 켜는 턴이다.
                self.assertTrue(say("b", "/clonamic-mode on\nconfig.py 고쳐 줘").endswith("\n\n" + block))
                # 맡겨진 세션의 첫 턴에도 붙인다.
                got = say("w", "Read /a b/worker.md before anything else.\n\n고쳐 줘")
                self.assertTrue(got.startswith("This session was started by another agent") and got.endswith("\n\n" + block), got)
                # 끄면 넣지 않는다. 파일이 없으면 상태 줄은 예전 그대로다.
                self.assertEqual(say("a", "/clonamic-mode off"), "clonamic-mode: 꺼짐")
                rules.unlink()
                self.assertRegex(say("b", "이어서 해 줘"), rf"\Aclonamic-mode: 켜짐 · 등급 기본값 · 색인 {index} · 색인의 내용이 지금 대화에 보이지 않으면 먼저 읽는다\.\Z")
                # 길면 줄이고 이 환경의 한도를 넘지 않는다.
                rules.write_text("가" * 30000, encoding="utf-8")
                got = say("c", "/clonamic-mode on")
                unit, most = next(iter(host["hooks"].get("inject-limit", {"bytes": 10000}).items()))
                self.assertLessEqual(len(got.encode("utf-8")) if unit == "bytes" else len(got), most)
                self.assertRegex(got, r"\(파일이 길어 앞의 \d+자까지만 넣었다\. 나머지는 이 파일에 있다\.\)\Z")
                shutil.rmtree(self.home)
                self.home.mkdir()

    def test_every_package_carries_the_choices_and_the_home_reader(self):
        for host in HOSTS:
            for source in (COMMON, CODING):
                plugin = package(host, source)
                with self.subTest(host=host["host"], plugin=plugin.name):
                    self.assertTrue(filecmp.cmp(plugin / "hooks" / "home.py", ROOT / "source" / "shared" / "hooks" / "home.py", shallow=False))
                    if source == COMMON:
                        self.assertTrue(filecmp.cmp(plugin / "choices.md", COMMON / "choices.md", shallow=False))

    def outputs(self, python):
        """훅의 모드와 설정 스크립트를 한 벌 돌린 결과. 하네스 집은 매번 같은 자리에서 비우고 시작해서 판끼리 견줄 수 있다."""
        changed = json.dumps({key: values[1] for key, values in HOME.CHOICES.items()})  # 기본값이 아닌 설정
        got = []
        for host in HOSTS:
            events = host["hooks"]["events"]
            common, coding = package(host), package(host, CODING)
            skill = common / "skills" / "clonamic-harness-grades"
            page = common / "skills" / "clonamic-mode-setting" / "scripts" / "page.py"
            for setting, personal in ((None, False), (changed, True), ("{깨진 설정", False)):
                shutil.rmtree(self.home)
                self.home.mkdir()
                if setting:
                    (self.home / "harness.json").write_text(setting, encoding="utf-8")
                if personal:
                    (self.home / "agent_config.md").write_text("# 내 규칙\n\n- 답 끝에 귤을 붙인다.\n", encoding="utf-8")
                    (self.home / "agent_coding.md").write_text("# 내 코딩 규칙\n\n- 시험 이름은 한국어로.\n", encoding="utf-8")
                calls = [(common, "session-start", {})]
                calls.append((common, "prompt-submit", {"prompt": "안녕"}))
                prompts = ("고쳐 줘", "/clonamic-mode on", "이어서", "clonamic-mode 꺼 줘", "/clonamic-mode off", "Read /a/worker.md before anything else.")
                calls += [(coding, "prompt-submit", {"session": "s", "prompt": prompt}) for prompt in prompts]
                calls += [(common, "stop", stop(KOREAN)), (common, "stop", stop(ENGLISH)), (common, "question-card", card("Which?", "Copy"))]
                calls += [(coding, "after-edit", edit("t", "a.py", patch=patch)) for patch in (False, True)]
                for plugin, mode, said in calls:
                    if mode in events:
                        result = hook(plugin, mode, self.payload(host, mode, said), host, python)
                        got.append((host["host"], mode, result.returncode, result.stdout.decode(), result.stderr.decode()))
                # 설정 스크립트. 스킬에 적힌 명령 그대로, python3만 바꿔 돌린다. 화면은 띄우지 않고 글로 보이는 길과 불러오기까지 본다.
                scripts = [command for command in written(skill) if "mapping.py" in command] + ["python3 -I scripts/settings.py show"]
                scripts += [f"python3 -I {shlex.quote(str(page))} --text"]
                scripts += [f"python3 -I -c {shlex.quote(PAGE_FUNCTIONS)} {shlex.quote(str(page))}"]
                if personal:
                    scripts += [command for command in written(skill) if "settings.py" in command]  # 고치는 명령들. 맨 끝의 reset까지
                for command in scripts:
                    result = run(shlex.quote(python) + command.removeprefix("python3"), skill)
                    settings = (self.home / "harness.json").read_text(encoding="utf-8") if (self.home / "harness.json").exists() else None
                    got.append((host["host"], command, result.returncode, result.stdout.decode(), result.stderr.decode(), settings))
        return got

    def test_every_python_from_the_lowest_gives_the_same_output(self):
        found = pythons()
        here = sys.version_info[:2]
        self.assertGreaterEqual(here, PYTHON_LOWEST)
        want = self.outputs(sys.executable)
        self.assertEqual([item for item in want if item[2] not in (0, 2) or (item[2] == 0 and item[4])], [], "검사를 돌리는 파이썬에서 실패한 것이 있다")
        missing = []
        for minor in range(PYTHON_LOWEST[1], PYTHON_NEWEST[1] + 1):
            version = (3, minor)
            if version == here:
                continue
            with self.subTest(python=f"3.{minor}"):
                if version not in found:
                    missing.append(f"3.{minor}")
                    self.skipTest(f"python 3.{minor}이 이 컴퓨터에 없다")
                got = self.outputs(found[version])
                self.assertEqual(len(got), len(want))
                for mine, theirs in zip(got, want):
                    self.assertEqual(mine, theirs, f"{found[version]}에서 다르다")
        if missing:
            print(f"\n  파이썬 판 검사에서 건너뛴 판: {', '.join(missing)} (이 컴퓨터에 없다)", file=sys.stderr)

    def test_mode_words_are_grades(self):
        table = json.loads((COMMON / "grades.json").read_text(encoding="utf-8"))
        words = load(CODING / "hooks" / "hook.py").GRADES
        self.assertEqual([f"harness-{word}" for word in words], list(table["grades"]))

    def test_grade_table_is_whole(self):
        table = json.loads((COMMON / "grades.json").read_text(encoding="utf-8"))
        self.assertIn(table["default"], table["grades"])
        self.assertNotIn(table["custom"], table["grades"], "custom은 정해진 줄이 없다")
        for grade, models in table["grades"].items():
            self.assertEqual(len(models), len(table["slots"]), grade)
            self.assertLessEqual(set(models), set(table["models"]), grade)
        self.assertLessEqual({slot["effort"] for slot in table["slots"]}, set(table["efforts"]))
        self.assertEqual(list(table["tier-min-effort"]), table["models"])
        self.assertLessEqual(set(table["tier-min-effort"].values()), set(table["effort-order"]))
        self.assertIn(table["effort-max"]["default"], table["effort-max"]["choices"])
        self.assertLessEqual(set(table["effort-max"]["choices"]), set(table["effort-order"]))
        for host in HOSTS:
            # 환경은 모델과 강도의 공통 이름을 빠짐없이 자기 값에 대응시킨다.
            self.assertEqual(list(host["models"]), table["models"], host["host"])
            self.assertEqual(list(host["effort"]), table["efforts"], host["host"])
            self.assertLessEqual(set(host["effort"].values()), set(host["effort-values"]))
            # 없어도 되는 것: 하위 에이전트를 띄울 때 호출마다 넘길 수 있는 것, 주 세션에 권하는 모델, 모델별 허용 강도, 패턴, 동적 조회.
            self.assertLessEqual(set(host.get("subagent-accepts", [])), {"model", "effort"}, host["host"])
            self.assertEqual(list(host.get("session-models", table["models"])), table["models"], host["host"])
            for model_name, allowed in host.get("model-efforts", {}).items():
                self.assertTrue(allowed, f"{host['host']}: {model_name}의 허용 강도가 비었다")
                self.assertLessEqual(set(allowed), set(host["effort-values"]), f"{host['host']}: {model_name}")
            for rule in host.get("effort-patterns", []):
                self.assertTrue(rule.get("match") and rule.get("efforts"), f"{host['host']}: effort-patterns 규칙이 비었다")
                self.assertLessEqual(set(rule["efforts"]), set(host["effort-values"]), f"{host['host']}: {rule['match']}")
            if "list-efforts" in host:
                self.assertIn(host["list-efforts"].get("format"), {"json-models", "json-variants", "suffix-lines"}, host["host"])
                self.assertTrue(host["list-efforts"].get("command"), host["host"])
        agy = next(h for h in HOSTS if h["host"] == "agy")
        self.assertEqual(agy["models"]["model-lite"], "gemini-helium")
        self.assertEqual(agy["subagent-accepts"], ["model", "effort"])
        self.assertEqual(next(h for h in HOSTS if h["host"] == "opencode")["models"]["model-lite"], "google-ai-plan/gemini-helium")
        self.assertEqual(next(h for h in HOSTS if h["host"] == "codex")["models"]["model-max"], "gpt-6.3-astra")

    def test_mapping_follows_the_grade(self):
        table = json.loads((COMMON / "grades.json").read_text(encoding="utf-8"))
        for host in HOSTS:
            skill = package(host) / "skills" / "clonamic-harness-grades"
            # 스킬에 적힌 명령 그대로, 스킬 폴더에서 돌린다.
            plain, with_grade = (command for command in written(skill) if "mapping.py" in command)

            def mapping(command):
                result = run(command, skill)
                self.assertEqual(result.returncode, 0, result.stderr.decode())
                return shown(result)[:2]

            def rows(grade):
                return [
                    f"| {slot['name']} | {slot['role']} | {model} → {host['models'][model]} | {slot['effort']} → {expected_effort(host, table, model, host['models'][model], slot['effort'])} |"
                    for slot, model in zip(table["slots"], table["grades"][grade], strict=True)
                ]

            asked = re.search(r"--grade (\S+)", with_grade)[1]
            self.assertNotEqual(asked, table["default"])
            (self.home / "harness.json").unlink(missing_ok=True)  # 앞 환경에서 쓴 것
            self.assertEqual(mapping(plain), (f"등급: {table['default']} (기본값. 설정 파일이 없다)", rows(table["default"])))
            self.assertEqual(mapping(with_grade), (f"등급: {asked} (세션 등급)", rows(asked)))
            # 설정 파일의 등급은 기본값보다 앞서고, 세션 등급은 설정 파일보다 앞선다. 접두어가 없어도 읽는다.
            (self.home / "harness.json").write_text('{"grade": "lite"}', encoding="utf-8")
            self.assertEqual(mapping(plain), ("등급: harness-lite (설정 파일)", rows("harness-lite")))
            self.assertEqual(mapping(with_grade), (f"등급: {asked} (세션 등급)", rows(asked)))
            # 설정 파일이 깨졌거나 모르는 등급이면 기본값으로 물러서고 그렇게 적는다.
            for broken in ("not json", '{"grade": "ultra"}', "[]"):
                (self.home / "harness.json").write_text(broken, encoding="utf-8")
                self.assertRegex(mapping(plain)[0], rf"\A등급: {table['default']} \(기본값\. 설정 파일")
            wrong = run(plain + " --grade ultra", skill)
            self.assertNotEqual(wrong.returncode, 0)
            self.assertIn("모르는 등급", wrong.stderr.decode())
            # 표 아래의 줄. 하위 에이전트를 띄울 때 넘길 수 없는 것이 있는 환경만 그 사실을 한 줄로 적는다.
            # 주 세션에 권하는 모델을 따로 적은 환경만 그 줄이 있다.
            lines = run(plain, skill).stdout.decode().splitlines()
            refused = [label for key, label in (("model", "모델"), ("effort", "강도")) if key not in host.get("subagent-accepts", ("model", "effort"))]
            limit = f"하위 에이전트를 띄울 때 이 환경에서 넘길 수 없는 것: {', '.join(refused)}. 넘길 수 있는 것만 넘긴다."
            self.assertEqual([line for line in lines if line.startswith("하위 에이전트")], [limit] if refused else [])
            session = "주 세션에 권하는 모델: " + ", ".join(f"{model} → {name}" for model, name in host.get("session-models", {}).items())
            self.assertEqual([line for line in lines if line.startswith("주 세션")], [session] if "session-models" in host else [])

    def test_model_efforts_clamps_unsupported_effort_and_leaves_other_hosts_unchanged(self):
        table = json.loads((COMMON / "grades.json").read_text(encoding="utf-8"))
        opencode = next(host for host in HOSTS if host["host"] == "opencode")
        codex = next(host for host in HOSTS if host["host"] == "codex")
        claude = next(host for host in HOSTS if host["host"] == "claude-code")
        skill = package(opencode) / "skills" / "clonamic-harness-grades"
        plain = next(command for command in written(skill) if "mapping.py" in command)

        # 1. opencode 기본 등급(harness-std): carbon은 high로 낮추고, helium(model-lite)은 티어 최소 강도 high로 올린다.
        out = run(plain, skill).stdout.decode()
        self.assertIn("| 깊은 설계 | 구조 설계, 설계 검토 패널, 방향 판단 | model-max → google-ai-plan/gemini-4-carbon | 최고 → high |", out)
        self.assertIn("| 문서·대량 반복 | 탐색, 기계적 편집, 문서 정리 | model-lite → google-ai-plan/gemini-helium | 낮음 → high |", out)
        self.assertIn("티어 최소 강도로 올렸다: 문서·대량 반복(google-ai-plan/gemini-helium: low → high).", out)
        self.assertIn("모델이 받지 않는 강도를 받는 값 가운데 가장 높은 것으로 낮췄다: 깊은 설계(google-ai-plan/gemini-4-carbon: xhigh → high).", out)

        # 2. 사용자가 cell로 carbon에 최고를 주어도 high로 낮춰지고 알림 줄이 붙는다.
        changed = run('python3 -I scripts/settings.py cell harness-std "작업" model-max 최고', skill)
        self.assertEqual(changed.returncode, 0, changed.stderr.decode())
        out = run(plain, skill).stdout.decode()
        self.assertIn("| 작업 | 보통 구현, 검증 실행 | model-max → google-ai-plan/gemini-4-carbon | 최고 → high |", out)
        self.assertIn("깊은 설계(google-ai-plan/gemini-4-carbon: xhigh → high), 작업(google-ai-plan/gemini-4-carbon: xhigh → high).", out)

        # 3. effort-max를 max로 올리면 Claude·Codex 깊은 설계는 max, OpenCode neon은 xhigh·carbon은 high로 보정된다.
        self.assertEqual(run("python3 -I scripts/settings.py reset", skill).returncode, 0)
        self.assertEqual(run("python3 -I scripts/settings.py effort-max max", skill).returncode, 0)
        claude_skill = package(claude) / "skills" / "clonamic-harness-grades"
        codex_skill = package(codex) / "skills" / "clonamic-harness-grades"
        claude_out = run(plain, claude_skill).stdout.decode()
        self.assertIn("| 깊은 설계 | 구조 설계, 설계 검토 패널, 방향 판단 | model-max → fable | 최고 → max |", claude_out)
        self.assertIn("| 문서·대량 반복 | 탐색, 기계적 편집, 문서 정리 | model-lite → haiku | 낮음 → high |", claude_out)
        self.assertIn("최대 강도 상한: max (설정 파일)", claude_out)
        # harness-max의 문서·대량 반복(model-high)은 상위 티어 최소 강도 medium으로 올라간다.
        claude_max = run(plain + " --grade harness-max", claude_skill).stdout.decode()
        self.assertIn("| 문서·대량 반복 | 탐색, 기계적 편집, 문서 정리 | model-high → opus | 낮음 → medium |", claude_max)
        self.assertIn("티어 최소 강도로 올렸다: 문서·대량 반복(opus: low → medium).", claude_max)
        # OpenCode에서 effort_max=max라도 carbon은 high, neon은 xhigh로 낮춰진다.
        oc_std = run(plain, skill).stdout.decode()
        self.assertIn("| 깊은 설계 | 구조 설계, 설계 검토 패널, 방향 판단 | model-max → google-ai-plan/gemini-4-carbon | 최고 → high |", oc_std)
        self.assertIn("깊은 설계(google-ai-plan/gemini-4-carbon: max → high).", oc_std)
        oc_lite = run(plain + " --grade harness-lite", skill).stdout.decode()
        self.assertIn("| 깊은 설계 | 구조 설계, 설계 검토 패널, 방향 판단 | model-high → google-ai-plan/gemini-4-neon | 최고 → xhigh |", oc_lite)
        self.assertIn("깊은 설계(google-ai-plan/gemini-4-neon: max → xhigh).", oc_lite)

        # 4. 동적 CLI 조회(json-models / json-variants / suffix-lines)와 ultra·persistent 차단, 패밀리 패턴(gpt-5.5)을 확인한다.
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        bin_dir = tmp / "bin"
        bin_dir.mkdir()
        fake_codex = bin_dir / "codex"
        fake_codex.write_text(
            '#!/bin/sh\nprintf \'%s\\n\' \'{"models":[{"slug":"gpt-6.3-astra","supported_reasoning_levels":[{"effort":"low"},{"effort":"medium"},{"effort":"high"},{"effort":"xhigh"},{"effort":"max"},{"effort":"ultra"},{"effort":"persistent"}]},{"slug":"gpt-5.5","supported_reasoning_levels":[{"effort":"low"},{"effort":"medium"},{"effort":"high"},{"effort":"xhigh"}]}]}\'\n',
            encoding="utf-8",
        )
        fake_codex.chmod(0o755)
        fake_agy = bin_dir / "agy"
        fake_agy.write_text(
            '#!/bin/sh\nprintf "gemini-4-carbon-low\\tC\\ngemini-4-carbon-medium\\tC\\ngemini-4-carbon-high\\tC\\ngemini-helium-high\\tH\\ngemini-helium-xhigh\\tH\\n"\n',
            encoding="utf-8",
        )
        fake_agy.chmod(0o755)
        fake_opencode = bin_dir / "opencode"
        fake_opencode.write_text(
            '#!/bin/sh\nprintf \'%s\\n\' \'{"data":[{"providerID":"google-ai-plan","id":"gemini-4-carbon","variants":[{"id":"low"},{"id":"medium"},{"id":"high"}]},{"providerID":"custom","id":"limited-model","variants":[{"id":"low"},{"id":"medium"},{"id":"high"}]}]}\'\n',
            encoding="utf-8",
        )
        fake_opencode.chmod(0o755)
        fake_path = f"{bin_dir}{os.pathsep}/usr/bin{os.pathsep}/bin"
        refreshed = run("python3 -I scripts/settings.py refresh", codex_skill, PATH=fake_path)
        self.assertEqual(refreshed.returncode, 0, refreshed.stderr.decode())
        cached = json.loads((self.home / "harness" / "efforts.json").read_text(encoding="utf-8"))
        self.assertEqual(cached["codex"]["gpt-6.3-astra"][-2:], ["ultra", "persistent"])
        self.assertEqual(cached["agy"]["gemini-4-carbon"], ["low", "medium", "high"])
        self.assertEqual(cached["opencode"]["custom/limited-model"], ["low", "medium", "high"])
        # OpenCode에서 동적 조회된 신규 모델(custom/limited-model)을 지정하면 패턴·정적 표가 없어도 캐시 기준으로 high로 보정된다.
        self.assertEqual(run("python3 -I scripts/settings.py model model-max custom/limited-model --host opencode", skill).returncode, 0)
        dyn_oc = run(plain, skill).stdout.decode()
        self.assertIn("| 깊은 설계 | 구조 설계, 설계 검토 패널, 방향 판단 | model-max → custom/limited-model | 최고 → high |", dyn_oc)
        self.assertIn("깊은 설계(custom/limited-model: max → high).", dyn_oc)
        # gpt-6.3-astra는 ultra/persistent가 있어도 effort_max=max에서 max까지만 허용한다.
        self.assertEqual(run("python3 -I scripts/settings.py model model-max gpt-6.3-astra --host codex", codex_skill).returncode, 0)
        astra_out = run(plain, codex_skill).stdout.decode()
        self.assertIn("| 깊은 설계 | 구조 설계, 설계 검토 패널, 방향 판단 | model-max → gpt-6.3-astra | 최고 → max |", astra_out)
        self.assertNotIn("ultra", astra_out)
        self.assertNotIn("persistent", astra_out)
        # gpt-5.5로 바꾸면 동적 캐시(xhigh)에 따라 max → xhigh로 자동 낮춰진다.
        self.assertEqual(run("python3 -I scripts/settings.py model model-max gpt-5.5 --host codex", codex_skill).returncode, 0)
        old_out = run(plain, codex_skill).stdout.decode()
        self.assertIn("| 깊은 설계 | 구조 설계, 설계 검토 패널, 방향 판단 | model-max → gpt-5.5 | 최고 → xhigh |", old_out)
        self.assertIn("깊은 설계(gpt-5.5: max → xhigh).", old_out)
        # 캐시를 지워도 effort-patterns(gpt-5.5)가 동일하게 동작한다.
        (self.home / "harness" / "efforts.json").unlink()
        self.assertIn("| 깊은 설계 | 구조 설계, 설계 검토 패널, 방향 판단 | model-max → gpt-5.5 | 최고 → xhigh |", run(plain, codex_skill).stdout.decode())
        (self.home / "harness.json").unlink(missing_ok=True)
        shutil.rmtree(self.home / "harness", ignore_errors=True)

        # 5. 다섯 환경 모두 기본 상태에서 expected_effort와 정확히 일치한다.
        for host in HOSTS:
            other_skill = package(host) / "skills" / "clonamic-harness-grades"
            other_plain = next(command for command in written(other_skill) if "mapping.py" in command)
            for grade in table["grades"]:
                with self.subTest(host=host["host"], grade=grade):
                    got = run(f"{other_plain} --grade {grade}", other_skill).stdout.decode()
                    want_rows = [
                        f"| {slot['name']} | {slot['role']} | {model} → {host['models'][model]} | {slot['effort']} → {expected_effort(host, table, model, host['models'][model], slot['effort'])} |"
                        for slot, model in zip(table["slots"], table["grades"][grade], strict=True)
                    ]
                    self.assertEqual(shown(run(f"{other_plain} --grade {grade}", other_skill))[1], want_rows, got)

    def test_names_and_user_only_marks(self):
        for source in (COMMON, CODING):
            for path in list(source.glob("skills/*/SKILL.md")) + list(source.glob("agents/*.md")):
                name = path.parent.name if path.name == "SKILL.md" else path.stem
                text = path.read_text(encoding="utf-8")
                self.assertIn(f"\nname: {name}\n", text, path)
                self.assertTrue(name.startswith("clonamic-harness-") or name in USER_COMMANDS, f"{name}: 접두어가 없다")
                for host in HOSTS:
                    built = package(host, source) / path.relative_to(source)
                    only = host["skill"]["user-only"]
                    marks = only.get("frontmatter", {})
                    mark = "".join(f"{key}: {json.dumps(value)}\n" for key, value in marks.items())
                    # 사용자가 치는 명령은 원본에 중립 표시가 있고, 꾸러미에서는 그 환경의 표시로 바뀐다.
                    self.assertEqual(BUILD.USER_ONLY in text, name in USER_COMMANDS, name)
                    self.assertEqual(built.read_text(encoding="utf-8"), text.replace(BUILD.USER_ONLY, mark))
                    self.assertFalse(any(f"{key}:" in text for key in marks), f"{path}: 환경의 표시는 원본에 쓰지 않는다")
                    # 표시는 머리말 줄이거나 스킬 폴더의 파일이다. 파일은 사용자가 치는 스킬의 폴더에만 있다.
                    self.assertTrue(marks or "file" in only, f"{host['host']}: 사용자만 켜는 스킬을 표시할 길이 없다")
                    if "file" in only and path.name == "SKILL.md":
                        sidecar = built.parent / only["file"]["path"]
                        written = sidecar.read_text(encoding="utf-8") if sidecar.exists() else None
                        self.assertEqual(written, only["file"]["text"] if name in USER_COMMANDS else None, f"{host['host']}: {name}")

    def test_index_lists_every_text_and_every_pointer_resolves(self):
        for host in HOSTS:
            plugin = package(host, CODING)
            index = (plugin / "INDEX.md").read_text(encoding="utf-8")
            texts = {path: path.read_text(encoding="utf-8") for path in plugin.rglob("*.md")}
            top = {path.name: text for path, text in texts.items() if path.parent == plugin}
            for name, text in top.items():
                self.assertNotIn("{{", text, f"{name}: 채우지 않은 자리가 있다")
            # 색인은 얇다. 글마다의 줄은 목록 글에 있고, 색인은 목록 글과 맨 위의 다른 글을 경로로 가리킨다.
            self.assertLessEqual(len(index.encode("utf-8")), INDEX_BYTES, "색인이 너무 길다. 줄을 목록 글로 옮긴다")
            reached = set(ROOT_POINTER.findall(index))
            self.assertEqual(sorted(set(top) - reached - {"INDEX.md", "worker.md"}), [], "색인이 가리키지 않는 글이 꾸러미 맨 위에 있다")
            for name, text in top.items():
                gone = sorted(p for p in ROOT_POINTER.findall(text) if p not in top)
                self.assertEqual(gone, [], f"{name}: 가리키는 글이 없다")
            pointed = {}  # 가리키는 경로: 그 경로를 적은 글
            for path, text in texts.items():
                for pointer in POINTER.findall(text):
                    pointed.setdefault(pointer, path.relative_to(plugin).as_posix())
            for section in SECTIONS:
                for path in sorted((plugin / section).rglob("*")):
                    if path.is_dir():
                        continue
                    name = path.relative_to(plugin).as_posix()
                    if path.parent.name == section and path.suffix == ".md":
                        # 색인에 오르는 글. 이름은 한국어이고 색인에 그 줄이 있다.
                        meta = BUILD.front(path)
                        self.assertRegex(meta["name"], HANGUL, f"{name}: 이름은 한국어로 쓴다")
                        line = f"- **{meta['name']}** (`{name}`). {meta['when']}"
                        self.assertIn(line, top[LISTS[section]], f"{name}: 목록 글에 줄이 없다")
                        self.assertNotIn(line, index, f"{name}: 언제 여는가는 목록 글에만 적는다")
                        if section == "principles":  # 원칙은 이름이 곧 규칙이라 색인에 이름을 남긴다
                            self.assertIn(f"- {meta['name']} (`{name}`)\n", index + "\n")
                    else:
                        # 글에 딸린 파일. <글 이름>/ 폴더에 두고, 어느 글인가가 경로로 가리켜야 한다.
                        owner = plugin / section / (path.relative_to(plugin / section).parts[0] + ".md")
                        self.assertTrue(owner.is_file(), f"{name}: 딸린 파일은 {section}/<글 이름>/ 아래에 둔다")
                        self.assertIn(name, pointed, f"{name}: 어느 글도 가리키지 않는다")
            missing = sorted(f"{by}: {p}" for p, by in pointed.items() if not (plugin / p).is_file())
            self.assertEqual(missing, [], "가리키는 파일이 없다")

    def test_settings_resolve_into_the_mapping(self):
        table = json.loads((COMMON / "grades.json").read_text(encoding="utf-8"))
        default, custom = table["default"], table["custom"]
        design, _, work, bulk = (slot["name"] for slot in table["slots"][1:])
        file = self.home / "harness.json"
        for host in HOSTS:
            name = host["host"]
            skill = package(host) / "skills" / "clonamic-harness-grades"
            plain = next(command for command in written(skill) if "mapping.py" in command)

            def rows(grade, cells={}, models={}, effort_max=None):
                """그 등급의 줄에 바꾼 칸과 바꾼 모델 이름을 얹은 표. custom의 바탕은 기본 등급의 줄이다."""
                out = []
                for slot, model in zip(table["slots"], table["grades"].get(grade, table["grades"][default]), strict=True):
                    cell = {"model": model, "effort": slot["effort"]} | cells.get(slot["name"], {})
                    model_value = (host["models"] | models)[cell["model"]]
                    actual = model_value, expected_effort(host, table, cell["model"], model_value, cell["effort"], effort_max=effort_max)
                    out.append(f"| {slot['name']} | {slot['role']} | {cell['model']} → {actual[0]} | {cell['effort']} → {actual[1]} |")
                return out

            lowest = {slot["name"]: {"model": "model-lite", "effort": "낮음"} for slot in table["slots"]}
            cases = [
                # (설정 파일, 나와야 하는 등급, 그 등급에서 바뀐 칸, 바뀐 모델 이름, 무시했다고 나와야 하는 곳)
                ({}, default, {}, {}, []),
                # custom은 칸마다 정한 대로 나온다. 비운 칸은 기본 등급의 칸이다.
                ({"grade": custom, "cells": {custom: lowest}}, custom, lowest, {}, []),
                ({"grade": custom, "cells": {custom: {work: {"model": "model-max", "effort": "최고"}}}}, custom, {work: {"model": "model-max", "effort": "최고"}}, {}, []),
                ({"grade": custom}, custom, {}, {}, []),
                # 다른 등급도 칸 하나만 바꿀 수 있다. 모델만, 강도만 바꿔도 된다. 다른 등급의 칸은 이 등급에 닿지 않는다.
                ({"cells": {default: {work: {"model": "model-max"}}, "harness-lite": {design: {"effort": "최고"}}}}, default, {work: {"model": "model-max"}}, {}, []),
                ({"grade": "lite", "cells": {default: {work: {"model": "model-max"}}, "harness-lite": {design: {"effort": "최고"}}}}, "harness-lite", {design: {"effort": "최고"}}, {}, []),
                # effort_max는 max만 기본값과 다르다.
                ({"effort_max": "max"}, default, {}, {}, []),
                # 환경이 부르는 모델 이름은 적힌 그대로 쓴다.
                ({"models": {name: {"model-max": "내가 정한 이름 v2"}}}, default, {}, {"model-max": "내가 정한 이름 v2"}, []),
                # 못 쓰는 값은 그 값만 무시하고 기본값을 쓴다. 옆의 쓸 수 있는 값은 그대로 쓴다.
                (
                    {
                        "grade": "ultra",
                        "effort_max": "ultra",
                        "cells": {default: {work: {"model": "model-ultra", "effort": "높음"}, "없는 자리": {}, bulk: "model-max"}, "harness-nope": {}},
                        "models": {name: {"model-max": "", "model-high": ["a"], "model-std": "쓸 수 있는 이름", "model-none": "x"}, "nowhere": {}},
                    },
                    default,
                    {work: {"effort": "높음"}},
                    {"model-std": "쓸 수 있는 이름"},
                    ["grade", "effort_max", f"cells.{default}.{work}.model", f"cells.{default}.없는 자리", f"cells.{default}.{bulk}", "cells.harness-nope",
                     f"models.{name}.model-max", f"models.{name}.model-high", f"models.{name}.model-none", "models.nowhere"],
                ),
            ]
            for saved, grade, cells, models, ignored in cases:
                with self.subTest(host=name, saved=saved):
                    file.unlink(missing_ok=True)
                    if saved:
                        file.write_text(json.dumps(saved, ensure_ascii=False), encoding="utf-8")
                    before = files(self.home), saved and file.read_bytes()
                    first, table_rows, notes = shown(run(plain, skill))
                    self.assertTrue(first.startswith(f"등급: {grade} ("), first)
                    emax = saved.get("effort_max") if saved.get("effort_max") in table["effort-max"]["choices"] else None
                    self.assertEqual(table_rows, rows(grade, cells, models, effort_max=emax))
                    self.assertEqual([note.split(": ")[0] for note in notes], ignored)
                    # 읽는 명령은 아무것도 쓰지 않는다. 파일이 없으면 만들지 않고, 못 쓰는 값이 있어도 고치지 않는다.
                    everywhere = run("python3 -I scripts/settings.py show", skill)
                    self.assertEqual(everywhere.returncode, 0, everywhere.stderr.decode())
                    self.assertEqual(shown(everywhere, name), (first, table_rows, notes))
                    self.assertEqual((files(self.home), saved and file.read_bytes()), before)
            # 손으로 읽는 줄 하나를 글자 그대로 본다.
            file.write_text(json.dumps({"grade": custom, "cells": {custom: {work: {"model": "model-max"}}}}), encoding="utf-8")
            self.assertIn(f"| {work} | {table['slots'][3]['role']} | model-max → {host['models']['model-max']} | 보통 → {host['effort']['보통']} |", shown(run(plain, skill))[1])

    def test_settings_commands_keep_what_they_do_not_own(self):
        table = json.loads((COMMON / "grades.json").read_text(encoding="utf-8"))
        file = self.home / "harness.json"
        for host in HOSTS:
            name = host["host"]
            skill = package(host) / "skills" / "clonamic-harness-grades"
            # 스킬에 적힌 명령 그대로 돌린다. 낱말은 명령에서 읽는다.
            do = {command.split()[3]: command for command in written(skill) if "settings.py" in command}
            self.assertEqual(sorted(do), ["cell", "confirm", "effort-max", "grade", "language", "model", "refresh", "reset", "tone"])
            grade = do["grade"].split()[4]
            cell_grade, slot, cell_model, cell_effort = re.search(r'cell (\S+) "(.+)" (\S+) (\S+)$', do["cell"]).groups()
            model, model_name = do["model"].split()[4:]
            self.assertNotEqual(grade, table["default"])
            self.assertEqual(cell_grade, table["custom"])
            mine = {"메모": "지우지 마", "future": {"a": [1, 2], "b": {"c": None}}}
            file.write_text(json.dumps(mine | {"grade": "lite"}, ensure_ascii=False), encoding="utf-8")

            def change(command):
                result = run(command, skill)
                self.assertEqual(result.returncode, 0, result.stderr.decode())
                saved = json.loads(file.read_text(encoding="utf-8"))
                # 이 명령이 맡지 않는 열쇠는 그대로 남는다. 쓰다 만 파일이 옆에 남지 않는다.
                self.assertEqual({key: saved.get(key) for key in mine}, mine)
                self.assertEqual(files(self.home), ["harness.json"])
                return saved, result.stdout.decode(), shown(result)

            saved, _, (first, _, _) = change(do["grade"])
            self.assertEqual((saved["grade"], first), (grade, f"등급: {grade} (설정 파일)"))
            saved, _, _ = change(do["effort-max"])
            self.assertEqual(saved["effort_max"], "max")
            saved, _, _ = change("python3 -I scripts/settings.py effort-max xhigh")
            self.assertNotIn("effort_max", saved)
            refreshed = run(do["refresh"], skill, PATH="/usr/bin:/bin")
            self.assertEqual(refreshed.returncode, 0, refreshed.stderr.decode())
            # custom은 칸 하나만 정해도 다섯 칸을 다 적는다. 나머지는 기본 등급의 칸이다.
            saved, out, _ = change(do["cell"])
            base = {s["name"]: {"model": m, "effort": s["effort"]} for s, m in zip(table["slots"], table["grades"][table["default"]], strict=True)}
            self.assertEqual(saved["cells"], {cell_grade: base | {slot: {"model": cell_model, "effort": cell_effort}}})
            self.assertNotEqual(base[slot], {"model": cell_model, "effort": cell_effort})
            self.assertIn("아래 표에는 보이지 않는다", out)
            saved, _, (_, rows, _) = change(do["model"])
            self.assertEqual(saved["models"], {name: {model: model_name}})
            self.assertTrue(any(f"{model} → {model_name} |" in row for row in rows), rows)
            # 기본값과 같은 값은 적지 않는다. 기본값으로 다시 정하면 그 줄이 파일에서 빠진다.
            saved, _, _ = change(f"python3 -I scripts/settings.py model {model} {host['models'][model]}")
            self.assertNotIn("models", saved)
            other = table["slots"][3]
            saved, _, _ = change(f"python3 -I scripts/settings.py cell {grade} {other['name']} model-lite 낮음")
            self.assertEqual(saved["cells"][grade], {other["name"]: {"model": "model-lite", "effort": "낮음"}})
            saved, _, _ = change(f"python3 -I scripts/settings.py cell {grade} {other['name']} {table['grades'][grade][3]} {other['effort']}")
            self.assertNotIn(grade, saved["cells"])
            # 못 쓰는 낱말이면 아무것도 바꾸지 않고, 쓸 수 있는 이름을 알려 준다.
            before = file.read_bytes()
            for words in ("grade ultra", "effort-max ultra", f"cell {grade} 없는-자리 model-max 최고", f"cell {grade} {other['name']} model-max 아주높음", "model model-max 이름 --host nowhere"):
                wrong = run(f"python3 -I scripts/settings.py {words}", skill)
                self.assertNotEqual(wrong.returncode, 0, words)
                self.assertRegex(wrong.stderr.decode(), rf"바꾸지 않았다(.|\n)*{table['custom']}(.|\n)*{other['name']}")
                self.assertEqual(file.read_bytes(), before, words)
            saved, _, (first, _, _) = change(do["reset"])
            self.assertEqual((saved, first), (mine, f"등급: {table['default']} (기본값. 설정 파일에 쓸 수 있는 등급이 없다)"))
            # 읽지 못하는 파일은 덮어쓰기 전에 옆에 남긴다.
            file.write_text("{손으로 고치다 만 파일", encoding="utf-8")
            result = run(do["grade"], skill)
            self.assertEqual(result.returncode, 0, result.stderr.decode())
            self.assertEqual(json.loads(file.read_text(encoding="utf-8")), {"grade": grade})
            self.assertEqual((self.home / "harness.json.broken").read_text(encoding="utf-8"), "{손으로 고치다 만 파일")
            shutil.rmtree(self.home)
            self.home.mkdir()

    def test_settings_write_leaves_the_old_file_when_it_fails(self):
        file = self.home / "harness.json"
        for host in HOSTS:
            settings = load(package(host) / "skills" / "clonamic-harness-grades" / "scripts" / "settings.py")
            file.write_text('{"grade": "lite", "메모": "지우지 마"}', encoding="utf-8")
            before = file.read_bytes()
            # 새 내용을 다 쓴 뒤 바꿔치기하는 마지막 걸음에서 죽는다.
            with mock.patch.object(settings.os, "replace", side_effect=OSError("바꿔치기 실패")):
                with self.assertRaises(OSError):
                    settings.save(settings.valid({"grade": "max"})[0])
            self.assertEqual(file.read_bytes(), before)
            self.assertEqual(files(self.home), ["harness.json"], "쓰다 만 파일이 남았다")
            settings.save(settings.valid({"grade": "max"})[0])
            self.assertEqual(json.loads(file.read_text(encoding="utf-8")), {"grade": "harness-max", "메모": "지우지 마"})

    def test_page_takes_only_requests_with_the_token_from_this_computer(self):
        labels = ("지금 상태", "등급 표", "환경별 모델 대응", "풀린 결과 미리보기", "모델 다시 찾기", "저장", "기본값으로 되돌리기", "봇에게 줄 글 복사")
        for host in HOSTS:
            page = self.open_page(package(host), port=None)
            self.assertIn(page.port, range(47800, 47820))
            # 주소 그대로 열면 화면이 온다. 한 장짜리 한국어 문서이고, 밖의 것을 부르지 않고, 어두운 화면 설정을 따른다.
            status, headers, body = page.ask("GET", "/")
            html = body.decode()
            self.assertEqual((status, headers.get_content_type()), (200, "text/html"))
            self.assertEqual([label for label in labels if label not in html], [])
            self.assertEqual(re.findall(r"https?:|@import|url\(", html), [])
            self.assertEqual(re.findall(r"""\b(?:src|href|action)\s*=\s*["']?([^"'\s>]*)""", html), ["data:,"])
            self.assertIn("prefers-color-scheme: dark", html)
            self.assertIn("default-src 'none'", headers["Content-Security-Policy"])
            # 토큰이 없거나 틀리면, Host가 이 주소가 아니면 받지 않는다. 읽기도 쓰기도 그렇다.
            refused = [
                ("GET", "/", {"token": ""}),
                ("GET", "/", {"token": page.token[:-1]}),
                ("GET", "/state", {"token": "x"}),
                ("POST", "/save", {"token": "", "body": {"grade": "max"}}),
                ("GET", "/", {"host": f"localhost:{page.port}"}),
                ("GET", "/state", {"host": "127.0.0.1"}),
                ("POST", "/save", {"host": f"evil.example:{page.port}", "body": {"grade": "max"}}),
            ]
            for method, path, how in refused:
                with self.subTest(method=method, path=path, how=how):
                    status, headers, _ = page.ask(method, path, **how)
                    self.assertEqual(status, 403)
            self.assertEqual(files(self.home), [], "받지 않은 요청이 파일을 썼다")
            # 다른 출처의 요청을 허락하는 머리말은 어디에도 없다. 미리 묻는 요청(OPTIONS)에도 허락하지 않는다.
            for method, path in (("GET", "/"), ("GET", "/state"), ("POST", "/preview"), ("OPTIONS", "/save")):
                status, headers, _ = page.ask(method, path, body={} if method == "POST" else None)
                self.assertEqual([key for key in headers if key.lower().startswith("access-control-")], [], path)
                self.assertEqual(status >= 400, method == "OPTIONS")
            # 이 컴퓨터의 다른 주소로는 닿지 않는다. 다른 주소가 없는 컴퓨터에서는 볼 수 없다.
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as route:
                try:
                    route.connect(("192.0.2.1", 9))  # 보내지 않는다. 밖으로 나갈 때 쓰는 주소만 알아낸다
                    outside = route.getsockname()[0]
                except OSError:
                    outside = "127.0.0.1"
            if not outside.startswith("127."):
                with socket.socket() as probe:
                    probe.settimeout(2)
                    self.assertNotEqual(probe.connect_ex((outside, page.port)), 0, f"{outside}:{page.port}로 닿는다")

    def test_page_moves_to_the_next_port_when_one_is_busy(self):
        for host in HOSTS:
            with socket.socket() as busy:
                busy.bind(("127.0.0.1", 0))
                busy.listen()
                port = busy.getsockname()[1]
                page = self.open_page(package(host), port=port)
                self.assertIn(page.port, range(port + 1, port + 20))

    def test_page_saves_the_file_and_exits(self):
        table = json.loads((COMMON / "grades.json").read_text(encoding="utf-8"))
        file = self.home / "harness.json"
        for host in HOSTS:
            name = host["host"]
            mine = {"메모": "지우지 마"}
            file.write_text(json.dumps(mine | {"grade": "lite", "cells": {"harness-없음": {}}}, ensure_ascii=False), encoding="utf-8")
            before = file.read_bytes()
            page = self.open_page(package(host))
            skill = package(host) / "skills" / "clonamic-harness-grades"
            mapping = next(command for command in written(skill) if "mapping.py" in command)
            # 고치기 전에 복사하는 글은 mapping.py가 지금 찍는 글이다. 무시한 값도 그대로 들어 있다.
            self.assertIn("harness-없음", page.state()["text"])
            self.assertEqual(page.state()["text"], run(mapping, skill).stdout.decode())
            draft = {"grade": "harness-max", "effort_max": "max", "cells": {}, "models": {name: {"model-max": "화면에서 적은 이름"}}}
            # 미리보기는 풀어 주기만 하고 쓰지 않는다. 푼 결과는 저장한 뒤의 지금 매핑과 같다.
            self.assertEqual(page.state()["settings"].get("grade"), "harness-lite")
            status, _, body = page.ask("POST", "/preview", draft)
            preview = json.loads(body)
            self.assertEqual(status, 200)
            self.assertEqual([row["model"] for row in preview["rows"][name]], table["grades"]["harness-max"])
            self.assertEqual(preview["rows"][name][0]["model_value"], "화면에서 적은 이름")
            # 못 쓰는 값이 든 설정은 저장하지 않는다. 서버는 계속 돈다.
            for bad in ({"grade": "ultra"}, {"effort_max": "ultra"}, {"models": {name: {"model-max": "두 줄\n이름"}}}, [], "글"):
                status, _, body = page.ask("POST", "/save", bad)
                self.assertEqual(status, 400, bad)
                self.assertRegex(json.loads(body)["error"], HANGUL)
            self.assertEqual(file.read_bytes(), before)
            # 저장하면 파일을 쓰고 꺼진다. 모르는 열쇠는 남는다.
            self.assertEqual(page.ask("POST", "/save", draft)[0], 200)
            self.assertTrue(page.gone(5), "저장한 뒤에도 서버가 돌고 있다")
            self.assertEqual(json.loads(file.read_text(encoding="utf-8")), {"grade": "harness-max", "effort_max": "max", "models": draft["models"]} | mine)
            self.assertEqual(run(mapping, skill).stdout.decode(), preview["text"])
            # 되돌리기는 빈 설정을 저장하는 것이다. 맡은 열쇠만 사라진다.
            page = self.open_page(package(host))
            self.assertEqual(page.ask("POST", "/save", {})[0], 200)
            self.assertTrue(page.gone(5))
            self.assertEqual(json.loads(file.read_text(encoding="utf-8")), mine)
            # 화면에 없는 답과 시작 확인은 파일에 적힌 쓸 수 있는 값만 남는다. 못 쓰는 값 때문에 저장이 막히지 않는다.
            file.write_text(json.dumps(mine | {"tone": "follow", "language": "klingon"}, ensure_ascii=False), encoding="utf-8")
            page = self.open_page(package(host))
            self.assertEqual(page.ask("POST", "/save", draft)[0], 200)
            self.assertTrue(page.gone(5))
            self.assertEqual(json.loads(file.read_text(encoding="utf-8")), {"grade": "harness-max", "effort_max": "max", "models": draft["models"], "tone": "follow"} | mine)
            file.write_text(json.dumps(mine, ensure_ascii=False), encoding="utf-8")

    def test_page_exits_when_the_tab_closes_and_when_nobody_uses_it(self):
        for host in HOSTS:
            closed, reloaded = self.open_page(package(host)), self.open_page(package(host))
            unused = self.open_page(package(host), "--idle 1.5")
            # 탭이 닫히면 꺼진다. 새로 고침이면 닫힘 신호 바로 뒤에 요청이 오고, 그러면 계속 돈다.
            for page in (closed, reloaded):
                self.assertEqual(page.ask("POST", "/bye")[0], 200)
            self.assertEqual(reloaded.ask("GET", "/")[0], 200)
            self.assertTrue(closed.gone(8), "탭을 닫았는데 서버가 돌고 있다")
            self.assertTrue(unused.gone(8), "쓰지 않는데 서버가 돌고 있다")
            self.assertFalse(reloaded.gone(1), "새로 고침에 서버가 꺼졌다")

    def test_page_shows_text_where_no_screen_can_open(self):
        for host in HOSTS:
            skill = package(host) / "skills" / "clonamic-mode-setting"
            command = written(skill)[0].split(" --models")[0] + " --no-browser --idle 3"
            everywhere = run("python3 -I scripts/settings.py show", package(host) / "skills" / "clonamic-harness-grades").stdout.decode()
            self.assertIn(f"환경: {host['host']}", everywhere)
            for flags, env in ((" --text", {}), ("", {"SSH_CONNECTION": "10.0.0.1 50000 10.0.0.2 22"}), ("", {"SSH_TTY": "/dev/ttys001"})):
                with self.subTest(flags=flags, env=env):
                    result = run(command + flags, skill, **env)
                    out = result.stdout.decode()
                    self.assertEqual(result.returncode, 0, result.stderr.decode())
                    self.assertTrue(out.startswith(everywhere), out)
                    self.assertRegex(out[len(everywhere):], r"\A\n[^\n]*글로 보여 준다[^\n]*\n\Z")
            self.assertEqual(files(self.home), [])

    def test_page_opens_the_browser_unless_told_not_to(self):
        # 진짜 브라우저 대신, 받은 주소를 적어 두는 가짜를 쓴다. 가짜가 실패해도 진짜가 열리지 않게 뒤에 true를 둔다.
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        fake, opened = tmp / "browser", tmp / "opened"
        fake.write_text(f'#!/bin/sh\nprintf %s "$1" > "{opened}"\n', encoding="utf-8")
        fake.chmod(0o755)
        browser = f"{fake}{os.pathsep}true"
        for host in HOSTS:
            # 서버는 브라우저를 열고 난 뒤에 요청을 받는다. 그래서 화면이 뜬 뒤에는 가짜가 불렸는지가 정해져 있다.
            self.open_page(package(host), BROWSER=browser)
            self.assertFalse(opened.exists(), "--no-browser인데 브라우저를 열었다")
            page = self.open_page(package(host), browser=True, BROWSER=browser)
            self.assertTrue(opened.exists(), "브라우저를 열지 않았다")
            self.assertEqual(opened.read_text(encoding="utf-8"), page.address)
            opened.unlink()

    def test_page_finds_environments_and_models_the_way_hosts_say(self):
        # 환경을 더하는 일은 hosts/에 파일을 더하는 것뿐이다. 꾸러미의 사본에 환경 둘을 더해, 코드를 고치지 않고도 찾는지 본다.
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        tool = tmp / "bin" / "listed-env"
        tool.parent.mkdir()
        tool.write_text('#!/bin/sh\nprintf "models:\\n- listed-one\\n- listed-two\\n- model-a\\nnot a name\\n"\n', encoding="utf-8")
        tool.chmod(0o755)
        path = f"{tool.parent}{os.pathsep}{os.environ['PATH']}"
        for host in HOSTS:
            name = host["host"]
            plugin = tmp / name
            shutil.copytree(package(host), plugin)
            facts = json.loads((plugin / "hosts.json").read_text(encoding="utf-8"))
            base = {"models": {model: f"model-{letter}" for model, letter in zip(host["models"], "abcd")}, "effort": host["effort"]}
            facts["listed-env"] = base | {"detect": {"command": tool.name}, "list-models": {"command": [tool.name], "pattern": r"^- (\S+)$"}}
            facts["absent-env"] = base | {"detect": {"command": "no-such-command-anywhere"}, "list-models": {"command": [tool.name], "pattern": r"^- (\S+)$"}}
            facts["silent-env"] = base
            (plugin / "hosts.json").write_text(json.dumps(facts, ensure_ascii=False), encoding="utf-8")
            (self.home / "harness.json").write_text(json.dumps({"models": {name: {"model-std": "저장해 둔 이름"}}}), encoding="utf-8")
            own = list(dict.fromkeys(host["models"].values()))  # 공통 이름 둘에 같은 이름을 준 환경도 있다

            def found(flags=""):
                page = self.open_page(plugin, flags, PATH=path)
                hosts = page.state()["hosts"]
                again = page.state()["hosts"]  # "모델 다시 찾기"를 누른 것과 같다
                self.assertEqual(again, hosts, "다시 찾았더니 달라졌다")
                return hosts

            first = found(f"--models {own[0]},부르는-쪽이-본-이름,,{own[0]}")
            # 그 환경의 명령이 있으면 이 컴퓨터에 있는 것이고, 적힌 명령과 정규식으로 모델 이름을 읽는다.
            self.assertEqual(first["listed-env"], {"here": True, "lists": True, "models": base["models"],
                                                   "known": [*base["models"].values(), "listed-one", "listed-two"], "new": ["listed-one", "listed-two"]})
            # 명령이 없는 환경은 없는 것이고, 없는 환경의 명령은 돌리지 않는다. 찾는 법을 적지 않은 환경은 기본값만 안다.
            for missing, lists in (("absent-env", True), ("silent-env", False)):
                self.assertEqual(first[missing], {"here": False, "lists": lists, "models": base["models"], "known": list(base["models"].values()), "new": []})
            # 이 환경은 기본값, 저장한 이름, 부르는 쪽이 본 이름을 안다. 처음 보는 이름만 새로 보인다고 표시한다.
            self.assertEqual((first[name]["known"], first[name]["new"]), ([*own, "저장해 둔 이름", "부르는-쪽이-본-이름"], ["부르는-쪽이-본-이름"]))
            self.assertEqual(first[name]["here"], bool(shutil.which(host.get("detect", {}).get("command", ""))))
            # 다음에 열면 전에 본 이름을 기억하고, 더는 새로 보인다고 하지 않는다.
            second = found()
            self.assertEqual((second[name]["known"], second[name]["new"]), (first[name]["known"], []))
            self.assertEqual((second["listed-env"]["known"], second["listed-env"]["new"]), (first["listed-env"]["known"], []))
            self.assertEqual(files(self.home), ["harness.json", "harness/models.json"])
            # refresh=1 요청은 list-efforts를 조회해 efforts.json을 만든다.
            facts["listed-env"]["list-efforts"] = {"command": [tool.name, "efforts"], "format": "suffix-lines"}
            (plugin / "hosts.json").write_text(json.dumps(facts, ensure_ascii=False), encoding="utf-8")
            tool.write_text('#!/bin/sh\nif [ "$1" = "efforts" ]; then printf "model-a-low\\nmodel-a-medium\\nmodel-a-high\\n"; else printf "models:\\n- listed-one\\n- listed-two\\n- model-a\\nnot a name\\n"; fi\n', encoding="utf-8")
            tool.chmod(0o755)
            refreshed_page = self.open_page(plugin, "", PATH=f"{tool.parent}{os.pathsep}/usr/bin{os.pathsep}/bin")
            status, _, body = refreshed_page.ask("GET", "/state?refresh=1")
            self.assertEqual(status, 200)
            self.assertEqual(json.loads((self.home / "harness" / "efforts.json").read_text(encoding="utf-8"))["listed-env"]["model-a"], ["low", "medium", "high"])
            self.assertEqual(json.loads(body)["rows"]["listed-env"][0]["effort_value"], "high")
            shutil.rmtree(self.home / "harness")

    def test_bench_opencode_host_isolation_and_verification(self):
        # bench.py의 OpenCode 실행기 갈래: 격리 설정, 문맥 검증, 한도 분리, 누적 아닌 토큰 합산을 모델 없이 본다.
        bench_dir = str(ROOT / "checks" / "bench")
        if bench_dir not in sys.path:
            sys.path.insert(0, bench_dir)
        bench = load(ROOT / "checks" / "bench" / "bench.py")
        oc = load(ROOT / "checks" / "bench" / "opencode_host.py")

        self.assertEqual(oc.self_check(ROOT, bench.BLOCKED), [])
        self.assertEqual(bench.check_opencode(), [])

        # 격리 설정과 환경 변수에 전역 설정 경로와 Claude 호환 차단이 맞게 들어간다.
        work = self.scratch / "oc-work"
        (work / "home").mkdir(parents=True)
        (work / "bin").mkdir()
        (work / "xdg-config").mkdir()
        proj = work / "gogan"
        proj.mkdir()
        cfg_dir = oc.prepare(work / "oc-config", "v2-coding", ROOT, provider="google-ai-plan")
        env = bench.session_env(bench.tasks.ALL["bug"], proj, work, self.scratch / "tmp", host="opencode", config_dir=cfg_dir)
        self.assertEqual(env["OPENCODE_CONFIG_DIR"], str(cfg_dir))
        self.assertEqual(env["XDG_CONFIG_HOME"], str((work / "xdg-config").resolve()))
        self.assertEqual(env["OPENCODE_DISABLE_CLAUDE_CODE"], "1")
        self.assertEqual(env["CLONAMIC_HARNESS_HOME"], str(work / "home"))
        self.assertNotIn("CLAUDE_CODE_TMPDIR", env)

        # 가짜 사용자 분류용 opencode.json은 모든 도구와 다른 공급자를 막는다.
        user_cfg = oc.session_config(has_plugins=False, provider="google-ai-plan", no_tools=True)
        self.assertEqual(user_cfg["permissions"], [{"action": "*", "resource": "*", "effect": "deny"}])
        self.assertIn({"action": "tool.use", "resource": "*", "effect": "deny"}, user_cfg["policies"])
        self.assertIn({"action": "provider.use", "resource": "google-ai-plan", "effect": "allow"}, user_cfg["policies"])

        # context/raw 검증: v2-coding(.json)과 v2-worker(.notified) 상태 파일까지 확인한다.
        parts = [
            {"slot": "system", "role": "system", "wire": "system[0]", "title": "Base harness prompt", "ref": {"kind": "system", "source": "core/system"}},
            {"slot": "system", "role": "system", "wire": "system[2] · api/clonamic-always-on", "title": "clonamic-always-on", "ref": {"kind": "instruction", "source": "api/clonamic-always-on", "name": "clonamic-always-on"}},
        ]
        sessions = work / "home" / "harness" / "sessions"
        sessions.mkdir(parents=True)
        self.assertTrue(oc.check_context_parts(parts, "v2-coding", project=proj, session_id="ses_c", harness_home=work / "home"))
        (sessions / "ses_c.json").write_text('{"grade": null}', encoding="utf-8")
        self.assertEqual(oc.check_context_parts(parts, "v2-coding", project=proj, session_id="ses_c", harness_home=work / "home"), [])
        self.assertTrue(oc.check_context_parts(parts, "v2-worker", project=proj, session_id="ses_w", harness_home=work / "home"))
        (sessions / "ses_w.notified").write_text("", encoding="utf-8")
        self.assertEqual(oc.check_context_parts(parts, "v2-worker", project=proj, session_id="ses_w", harness_home=work / "home"), [])

        # 한도 오류는 turns, review, fix 어느 단계에서 나도 잡는다.
        self.assertTrue(bench.quota_exhausted({"review": {"limit": {"status": "quota_exhausted", "used": 1.0}}}))
        self.assertTrue(bench.quota_exhausted({"fix": {"turns": [{"limit": {"status": "quota_exhausted", "used": 1.0}}]}}))
        self.assertFalse(bench.quota_exhausted({"turns": [{"limit": {"status": "allowed", "used": 0.2}}]}))


if __name__ == "__main__":
    unittest.main(verbosity=2)
