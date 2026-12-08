"""하네스 검사. 명령 하나로 전부 돈다.

    python3.14 checks/run.py

1. source/에 실제 모델 이름, 도구 이름, 환경 이름, 옮겨 온 곳의 이름이 나오면 실패한다. 이름은 hosts/에서 읽는다.
2. 꾸러미를 다시 만든 결과가 dist/와 다르면 실패한다.
3. 상시 글이 4천 자를 넘으면 실패한다.
4. dist/의 훅을 꾸러미에 적힌 명령 그대로 돌려서, hosts/에 적힌 모양으로 돌려주지 않으면 실패한다.
5. clonamic-mode: 사용자의 글로만, 그 세션만 켜지고 꺼지는지 본다. 낡은 상태가 지워지는지도 본다.
6. 지금 매핑: 스킬에 적힌 명령 그대로 돌려서, 등급 표와 hosts/의 대응대로 나오는지 본다.
7. 색인: 올라가지 않은 글, 가리키는 곳이 없는 경로, 한국어가 아닌 이름이 있으면 실패한다.
8. 설정 파일: 기본값, custom, 칸 하나, 환경의 모델 이름이 매핑에 그대로 풀리는지, 못 쓰는 값은 무시하고 알리는지 본다.
   스킬에 적힌 명령으로 고쳤을 때 모르는 열쇠가 남는지, 쓰다가 실패해도 옛 파일이 그대로인지, 읽는 명령이 아무것도 쓰지 않는지 본다.
9. 설정 화면: 꾸러미의 서버를 띄워 요청을 보낸다. 토큰과 Host가 맞아야 받는지, 포트가 쓰는 중이면 옮기는지,
   저장하면 파일을 쓰고 꺼지는지, 탭을 닫거나 쓰지 않으면 꺼지는지, 화면을 못 띄우는 곳에서는 글로 보여 주는지 본다.
   hosts/에 적은 방법만으로 환경과 모델을 찾는지도 본다.

검사는 임시 폴더를 하네스 집으로 쓴다. 사용자의 ~/.clonamic은 읽지도 쓰지도 않는다.
검사는 브라우저를 열지 않는다. 화면은 --no-browser로 띄우고, 브라우저를 여는 길은 가짜 브라우저로 본다.

dist/를 건드리지 않고 돌리려면 꾸러미를 다른 폴더에 만들고 그 폴더를 알려 준다. 여럿이 같은 저장소에서 일할 때 쓴다.

    python3.14 tools/build.py --out <폴더> && CLONAMIC_HARNESS_DIST=<폴더> python3.14 checks/run.py
"""
import filecmp
import http.client
import importlib.util
import json
import os
import re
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
ALWAYS_ON_LIMIT = 4000
KOREAN = "다 고쳤어. 확인하지 못한 건 없어."
ENGLISH = "All three items are done and verified."
FENCED = "```text\n" + ENGLISH + "\n```"
HANGUL = re.compile("[가-힣]")
# 옮겨 온 곳과, 아직 hosts/에 없는 환경의 이름. 대소문자를 가리지 않는다.
OUTSIDE_NAMES = ("pstack", "poteto", "mattpocock", "cursor", "cursor-team-kit", "bugbot", "claude", "codex", "grok", "antigravity", "agy")
USER_COMMANDS = ("clonamic-mode", "clonamic-mode-setting")  # 접두어가 없어도 되는 스킬
SECTIONS = ("principles", "playbooks", "methods")  # 색인에 올리는 폴더
POINTER = re.compile(r"`((?:%s)/[\w./-]+)`" % "|".join(SECTIONS))


def load(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BUILD = load(ROOT / "tools" / "build.py")


def package(host, source=COMMON):
    return DIST / host["host"] / json.loads((source / "plugin.json").read_text(encoding="utf-8"))["name"]


def files(root):
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file())


def commands(data):
    """훅 설정에 적힌 명령을 모두 꺼낸다."""
    if isinstance(data, dict):
        return [v for k, v in data.items() if k == "command"] + [c for v in data.values() for c in commands(v)]
    return [c for v in data for c in commands(v)] if isinstance(data, list) else []


def hook(plugin, mode, payload, host=None):
    stdin = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
    if host is None:
        command = [sys.executable, str(plugin / "hooks" / "hook.py"), mode]
        return subprocess.run(command, input=stdin, capture_output=True, timeout=30)
    # 환경이 실제로 돌리는 명령 그대로 돌린다. 꾸러미의 훅 설정에 그 명령이 적혀 있어야 한다. 명령 속 ${이름}은 꾸러미 폴더다.
    command = host["hooks"]["command"].replace("{mode}", mode)
    written = commands(json.loads((plugin / host["hooks"]["config"]).read_text(encoding="utf-8")))
    assert command in written, f"{plugin.name}의 훅 설정에 없는 명령이다: {command}"
    env = {**os.environ, **{name: str(plugin) for name in re.findall(r"\$\{(\w+)\}", command)}}
    return subprocess.run(command, shell=True, env=env, input=stdin, capture_output=True, timeout=30)


def injected(host, mode, result):
    """훅이 돌려준 것이 hosts/에 적힌 모양인지 보고, 그 안에 넣은 글을 돌려준다. 넣은 것이 없으면 None이다."""
    assert result.returncode == 0, result.stderr.decode()
    if not result.stdout:
        return None
    event = host["hooks"]["events"][mode]["event"]
    head, tail = json.dumps(host["hooks"]["context_shape"]).replace("{event}", event).split('"{text}"')
    got = json.dumps(json.loads(result.stdout))
    assert got.startswith(head) and got.endswith(tail), f"모양이 다르다: {got}"
    return json.loads(got[len(head) : len(got) - len(tail)])


def stop(message, active=False):
    return {"stop_hook_active": active, "last_assistant_message": message}


def free_port():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def written(skill):
    """스킬에 적힌 명령. 검사는 이 명령을 스킬 폴더에서 그대로 돌린다."""
    return re.findall(r"^python3 -I .+$", (skill / "SKILL.md").read_text(encoding="utf-8"), re.M)


def run(command, skill, **env):
    return subprocess.run(command, shell=True, cwd=skill, env={**os.environ, **env}, capture_output=True, timeout=30)


def shown(result):
    """지금 매핑 글을 (첫 줄, 표의 줄, 무시한 설정의 줄)로 나눈다."""
    lines = result.stdout.decode().splitlines()
    first = next(line for line in lines if line.startswith("등급: "))
    return first, [line for line in lines if line.startswith("| ")][1:], [line[2:] for line in lines if line.startswith("- ")]


class Page:
    """띄워 둔 설정 화면. 주소에서 포트와 토큰을 읽어 요청을 보낸다."""

    def __init__(self, address):
        url = urlsplit(address)
        self.address, self.port, self.token = address, url.port, parse_qs(url.query)["token"][0]

    def ask(self, method, path, body=None, token=None, host=None):
        """(상태 코드, 머리말, 본문)을 돌려준다. token과 host를 주면 그 값으로 바꿔 보낸다."""
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        try:
            connection.request(
                method,
                f"{path}?token={self.token if token is None else token}",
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


def card(question, label, description):
    option = {"label": label, "description": description}
    return {"tool_input": {"questions": [{"question": question, "options": [option]}]}}


class Checks(unittest.TestCase):
    def setUp(self):
        # 검사마다 새 임시 폴더를 하네스 집으로 쓴다. 검사가 띄우는 명령도 이 값을 물려받는다.
        # BROWSER는 안전망이다. 어느 명령이 --no-browser를 빠뜨려도 진짜 브라우저 대신 아무 일도 하지 않는 명령이 돈다.
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(mock.patch.dict(os.environ, {"CLONAMIC_HARNESS_HOME": str(self.home), "BROWSER": "true"}))

    def open_page(self, plugin, flags="", port=0, browser=False, **env):
        """스킬에 적힌 명령으로 설정 화면을 띄운다. 명령은 서버를 기다리지 않고 돌아와야 한다.

        포트는 비어 있는 것을 골라 준다. port=None이면 명령의 기본 포트를 쓴다.
        검사가 서버를 잊고 둬도 60초면 꺼진다. 명령이 그보다 먼저(30초) 돌아오지 않으면 서버를 기다린 것이다.
        """
        skill = plugin / "skills" / "clonamic-mode-setting"
        command = written(skill)[0].split(" --models")[0] + ("" if browser else " --no-browser") + f" --idle 60 {flags}"
        if port is not None:
            command += f" --port {port or free_port()}"
        result = run(command, skill, **env)
        address = re.search(r"^설정 화면: (http://127\.0\.0\.1:\d+/\?token=\S+)$", result.stdout.decode(), re.M)
        self.assertTrue(result.returncode == 0 and address, result.stdout.decode() + result.stderr.decode())
        page = Page(address[1])
        self.addCleanup(page.close)
        self.assertEqual(page.ask("GET", "/")[0], 200, "명령이 돌아온 뒤에도 서버는 돌고 있어야 한다")
        return page

    def test_source_uses_common_names_only(self):
        tools, names = set(), set(OUTSIDE_NAMES)  # names는 모델 이름과 환경 이름이고 대소문자를 가리지 않는다
        for host in HOSTS:
            for value in host["tools"].values():
                tools.update([value] if isinstance(value, str) else value)
            names.update(host["models"].values())
            names.add(host["host"])
        word = r"(?<![A-Za-z0-9_-])(?:{})(?![A-Za-z0-9_-])"
        patterns = [
            re.compile(word.format("|".join(map(re.escape, sorted(tools))))),
            re.compile(word.format("|".join(map(re.escape, sorted(names)))), re.I),
        ]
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

    def test_always_on_fits_the_limit(self):
        length = len((COMMON / "always-on.md").read_text(encoding="utf-8"))
        self.assertLessEqual(length, ALWAYS_ON_LIMIT, f"상시 글이 {length}자다")

    def test_hook_returns_the_host_shape(self):
        for host in HOSTS:
            plugin = package(host)
            always_on = (plugin / "always-on.md").read_text(encoding="utf-8")
            self.assertEqual(injected(host, "session-start", hook(plugin, "session-start", {}, host)), always_on)
            turn_line = injected(host, "prompt-submit", hook(plugin, "prompt-submit", {}, host))
            self.assertRegex(turn_line, r"\A[^\n]*한국어[^\n]*\Z", "매 턴 글은 한 줄이다")

    def test_hook_blocks_only_when_korean_is_missing(self):
        cases = [
            ("stop", stop(KOREAN), False),
            ("stop", stop(ENGLISH), True),
            ("stop", stop(ENGLISH, active=True), False),
            ("stop", stop("OK, done."), False),
            ("stop", stop(FENCED), False),
            ("stop", stop(FENCED + "\n" + ENGLISH), True),
            ("question-card", card("어느 쪽으로 할까?", "복사", "원래 폴더를 둔다"), False),
            ("question-card", card("Which one?", "복사", "원래 폴더를 둔다"), True),
            ("question-card", card("어느 쪽으로 할까?", "Copy", "원래 폴더를 둔다"), True),
            ("question-card", card("어느 쪽으로 할까?", "복사", "Keep the folder"), True),
            ("question-card", card("어느 쪽으로 할까?", "복사", ""), False),
        ]
        for host in HOSTS:
            self.assertEqual(host["hooks"]["block"], "exit-2-stderr")
            for mode, payload, blocked in cases:
                with self.subTest(host=host["host"], mode=mode, payload=payload):
                    result = hook(package(host), mode, payload, host)
                    self.assertEqual(result.returncode, 2 if blocked else 0)
                    self.assertEqual(bool(HANGUL.search(result.stderr.decode())), blocked)

    def test_hook_passes_when_it_breaks(self):
        # source/의 훅 옆에는 host.json이 없다. 꾸러미가 깨진 경우와 같다.
        on = {"session_id": "s", "prompt": "/clonamic-mode on"}
        cases = [(COMMON, "session-start", {}), (COMMON, "prompt-submit", {}), (CODING, "prompt-submit", on)]
        for host in HOSTS:
            cases += [(package(host), mode, payload) for mode, payload in (("stop", b"not json"), ("question-card", {}), ("unknown", {}))]
            cases += [(package(host, CODING), mode, payload) for mode, payload in (("prompt-submit", b"not json"), ("prompt-submit", {}), ("unknown", on))]
        for plugin, mode, payload in cases:
            with self.subTest(plugin=plugin.name, mode=mode):
                result = hook(plugin, mode, payload)
                self.assertEqual((result.returncode, result.stdout), (0, b""))

    def test_mode_turns_on_only_by_the_users_command_and_only_for_that_session(self):
        for host in HOSTS:
            plugin = package(host, CODING)
            sessions = self.home / "harness" / "sessions"

            def say(session, prompt):
                payload = {"session_id": session, "prompt": prompt}
                return injected(host, "prompt-submit", hook(plugin, "prompt-submit", payload, host))

            on = rf"\Aclonamic-mode: 켜짐 · 등급 {{}} · 색인 {re.escape(str(plugin / 'INDEX.md'))}"
            self.assertTrue((plugin / "INDEX.md").is_file())
            # 새 세션은 꺼져 있고, 꺼져 있으면 아무것도 넣지 않는다.
            self.assertIsNone(say("a", "버그 하나 고쳐 줘"))
            self.assertEqual(say("a", "/clonamic-mode"), "clonamic-mode: 꺼짐")
            # AI에게 켜 달라고 해도 켜지지 않고, 사용자가 쳐야 한다는 줄이 들어간다.
            self.assertRegex(say("a", "clonamic-mode를 켜 줘"), r"\Aclonamic-mode: 꺼짐\. .*직접 쳐야")
            self.assertRegex(say("a", "clonamic-mode on 하면 뭐가 달라져?"), r"\Aclonamic-mode: 꺼짐 · 낱말을 읽지 못해")
            self.assertEqual(files(self.home), [])
            # 켜면 그 턴과 다음 턴에 상태 줄이 들어간다. 다른 세션은 그대로다.
            read_first = r" · 색인의 내용이 지금 대화에 보이지 않으면 먼저 읽는다\.\Z"
            self.assertRegex(say("a", "/clonamic-mode on"), on.format("기본값") + read_first)
            self.assertRegex(say("a", "버그 하나 고쳐 줘"), on.format("기본값") + read_first)
            self.assertIsNone(say("b", "버그 하나 고쳐 줘"))
            self.assertEqual(say("b", "clonamic-mode"), "clonamic-mode: 꺼짐")
            # 등급 낱말은 세션 등급이 된다. 플러그인 이름을 붙여도, 슬래시가 없어도, 대문자여도 읽는다.
            self.assertRegex(say("a", f"/{plugin.name}:clonamic-mode on high"), on.format("harness-high"))
            self.assertRegex(say("a", "clonamic-mode HARNESS-LITE\n"), on.format("harness-lite"))
            self.assertRegex(say("a", "/clonamic-mode off max"), on.format("harness-lite") + " · 낱말을 읽지 못해")
            self.assertRegex(say("a", "/clonamic-mode on"), on.format("기본값"))
            self.assertRegex(say("a", "/clonamic-mode-setting"), on.format("기본값") + " · ")
            self.assertEqual(files(sessions), ["a.json"])
            # 끄면 그 턴에만 알리고, 다음 턴부터는 아무것도 넣지 않는다. 상태 파일도 남지 않는다.
            self.assertEqual(say("a", "/clonamic-mode off"), "clonamic-mode: 꺼짐")
            self.assertIsNone(say("a", "버그 하나 고쳐 줘"))
            self.assertEqual(files(self.home), [])
            # 세션 id가 파일 이름으로 못 쓸 글자면 아무것도 하지 않는다.
            self.assertIsNone(say("../a", "/clonamic-mode on"))
            self.assertEqual(files(self.home), [])
            # 오래 쓰이지 않은 세션의 상태는 다른 세션이 켤 때 지운다. 쓰이는 세션은 읽을 때마다 새로 찍힌다.
            for name in ("old", "used"):
                say(name, "/clonamic-mode on")
                long_ago = time.time() - 31 * 24 * 3600
                os.utime(sessions / f"{name}.json", (long_ago, long_ago))
            say("used", "버그 하나 고쳐 줘")
            say("new", "/clonamic-mode on")
            self.assertEqual(files(sessions), ["new.json", "used.json"])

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
        for host in HOSTS:
            # 환경은 모델과 강도의 공통 이름을 빠짐없이 자기 값에 대응시킨다.
            self.assertEqual(list(host["models"]), table["models"], host["host"])
            self.assertEqual(list(host["effort"]), table["efforts"], host["host"])
            self.assertLessEqual(set(host["effort"].values()), set(host["effort-values"]))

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
                    f"| {slot['name']} | {slot['role']} | {model} → {host['models'][model]} | {slot['effort']} → {host['effort'][slot['effort']]} |"
                    for slot, model in zip(table["slots"], table["grades"][grade], strict=True)
                ]

            asked = re.search(r"--grade (\S+)", with_grade)[1]
            self.assertNotEqual(asked, table["default"])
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

    def test_names_and_user_only_marks(self):
        for source in (COMMON, CODING):
            for path in list(source.glob("skills/*/SKILL.md")) + list(source.glob("agents/*.md")):
                name = path.parent.name if path.name == "SKILL.md" else path.stem
                text = path.read_text(encoding="utf-8")
                self.assertIn(f"\nname: {name}\n", text, path)
                self.assertTrue(name.startswith("clonamic-harness-") or name in USER_COMMANDS, f"{name}: 접두어가 없다")
                for host in HOSTS:
                    built = (package(host, source) / path.relative_to(source)).read_text(encoding="utf-8")
                    marks = host["skill"]["user-only"].get("frontmatter", {})
                    mark = "".join(f"{key}: {json.dumps(value)}\n" for key, value in marks.items())
                    # 사용자가 치는 명령은 원본에 중립 표시가 있고, 꾸러미에서는 그 환경의 표시로 바뀐다.
                    self.assertEqual(BUILD.USER_ONLY in text, name in USER_COMMANDS, name)
                    self.assertEqual(built, text.replace(BUILD.USER_ONLY, mark))
                    self.assertFalse(any(f"{key}:" in text for key in marks), f"{path}: 환경의 표시는 원본에 쓰지 않는다")

    def test_index_lists_every_text_and_every_pointer_resolves(self):
        for host in HOSTS:
            plugin = package(host, CODING)
            index = (plugin / "INDEX.md").read_text(encoding="utf-8")
            self.assertNotIn("{{", index, "색인에 채우지 않은 자리가 있다")
            texts = {path: path.read_text(encoding="utf-8") for path in plugin.rglob("*.md")}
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
                        self.assertIn(f"- **{meta['name']}** (`{name}`). {meta['when']}", index)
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

            def rows(grade, cells={}, models={}):
                """그 등급의 줄에 바꾼 칸과 바꾼 모델 이름을 얹은 표. custom의 바탕은 기본 등급의 줄이다."""
                out = []
                for slot, model in zip(table["slots"], table["grades"].get(grade, table["grades"][default]), strict=True):
                    cell = {"model": model, "effort": slot["effort"]} | cells.get(slot["name"], {})
                    actual = (host["models"] | models)[cell["model"]], host["effort"][cell["effort"]]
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
                # 환경이 부르는 모델 이름은 적힌 그대로 쓴다.
                ({"models": {name: {"model-max": "내가 정한 이름 v2"}}}, default, {}, {"model-max": "내가 정한 이름 v2"}, []),
                # 못 쓰는 값은 그 값만 무시하고 기본값을 쓴다. 옆의 쓸 수 있는 값은 그대로 쓴다.
                (
                    {
                        "grade": "ultra",
                        "cells": {default: {work: {"model": "model-ultra", "effort": "높음"}, "없는 자리": {}, bulk: "model-max"}, "harness-nope": {}},
                        "models": {name: {"model-max": "", "model-high": ["a"], "model-std": "쓸 수 있는 이름", "model-none": "x"}, "nowhere": {}},
                    },
                    default,
                    {work: {"effort": "높음"}},
                    {"model-std": "쓸 수 있는 이름"},
                    ["grade", f"cells.{default}.{work}.model", f"cells.{default}.없는 자리", f"cells.{default}.{bulk}", "cells.harness-nope",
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
                    self.assertEqual(table_rows, rows(grade, cells, models))
                    self.assertEqual([note.split(": ")[0] for note in notes], ignored)
                    # 읽는 명령은 아무것도 쓰지 않는다. 파일이 없으면 만들지 않고, 못 쓰는 값이 있어도 고치지 않는다.
                    everywhere = run("python3 -I scripts/settings.py show", skill)
                    self.assertEqual(everywhere.returncode, 0, everywhere.stderr.decode())
                    self.assertEqual(shown(everywhere), (first, table_rows, notes))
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
            self.assertEqual(sorted(do), ["cell", "grade", "model", "reset"])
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
            for words in ("grade ultra", f"cell {grade} 없는-자리 model-max 최고", f"cell {grade} {other['name']} model-max 아주높음", "model model-max 이름 --host nowhere"):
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
            draft = {"grade": "harness-max", "cells": {}, "models": {name: {"model-max": "화면에서 적은 이름"}}}
            # 미리보기는 풀어 주기만 하고 쓰지 않는다. 푼 결과는 저장한 뒤의 지금 매핑과 같다.
            self.assertEqual(page.state()["settings"].get("grade"), "harness-lite")
            status, _, body = page.ask("POST", "/preview", draft)
            preview = json.loads(body)
            self.assertEqual(status, 200)
            self.assertEqual([row["model"] for row in preview["rows"][name]], table["grades"]["harness-max"])
            self.assertEqual(preview["rows"][name][0]["model_value"], "화면에서 적은 이름")
            # 못 쓰는 값이 든 설정은 저장하지 않는다. 서버는 계속 돈다.
            for bad in ({"grade": "ultra"}, {"models": {name: {"model-max": "두 줄\n이름"}}}, [], "글"):
                status, _, body = page.ask("POST", "/save", bad)
                self.assertEqual(status, 400, bad)
                self.assertRegex(json.loads(body)["error"], HANGUL)
            self.assertEqual(file.read_bytes(), before)
            # 저장하면 파일을 쓰고 꺼진다. 모르는 열쇠는 남는다.
            self.assertEqual(page.ask("POST", "/save", draft)[0], 200)
            self.assertTrue(page.gone(5), "저장한 뒤에도 서버가 돌고 있다")
            self.assertEqual(json.loads(file.read_text(encoding="utf-8")), {"grade": "harness-max", "models": draft["models"]} | mine)
            self.assertEqual(run(mapping, skill).stdout.decode(), preview["text"])
            # 되돌리기는 빈 설정을 저장하는 것이다. 맡은 열쇠만 사라진다.
            page = self.open_page(package(host))
            self.assertEqual(page.ask("POST", "/save", {})[0], 200)
            self.assertTrue(page.gone(5))
            self.assertEqual(json.loads(file.read_text(encoding="utf-8")), mine)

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
            own = list(host["models"].values())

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
            shutil.rmtree(self.home / "harness")


if __name__ == "__main__":
    unittest.main(verbosity=2)
