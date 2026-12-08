"""하네스 검사. 명령 하나로 전부 돈다.

    python3.14 checks/run.py

1. source/에 실제 모델 이름, 도구 이름, 환경 이름, 옮겨 온 곳의 이름이 나오면 실패한다. 이름은 hosts/에서 읽는다.
2. 꾸러미를 다시 만든 결과가 dist/와 다르면 실패한다.
3. 상시 글이 4천 자를 넘으면 실패한다.
4. dist/의 훅을 꾸러미에 적힌 명령 그대로 돌려서, hosts/에 적힌 모양으로 돌려주지 않으면 실패한다.
5. clonamic-mode: 사용자의 글로만, 그 세션만 켜지고 꺼지는지 본다. 낡은 상태가 지워지는지도 본다.
6. 지금 매핑: 스킬에 적힌 명령 그대로 돌려서, 등급 표와 hosts/의 대응대로 나오는지 본다.
7. 색인: 올라가지 않은 글, 가리키는 곳이 없는 경로, 한국어가 아닌 이름이 있으면 실패한다.

검사는 임시 폴더를 하네스 집으로 쓴다. 사용자의 ~/.clonamic은 읽지도 쓰지도 않는다.

dist/를 건드리지 않고 돌리려면 꾸러미를 다른 폴더에 만들고 그 폴더를 알려 준다. 여럿이 같은 저장소에서 일할 때 쓴다.

    python3.14 tools/build.py --out <폴더> && CLONAMIC_HARNESS_DIST=<폴더> python3.14 checks/run.py
"""
import filecmp
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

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
# 글을 옮기는 동안만 쓴다. 이 문서의 표에 있는 경로는 아직 파일이 없어도 가리킬 수 있다. 문서를 지우면 모두 있어야 한다.
PLAN = ROOT / "docs" / "옮기기-안내.md"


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


def card(question, label, description):
    option = {"label": label, "description": description}
    return {"tool_input": {"questions": [{"question": question, "options": [option]}]}}


class Checks(unittest.TestCase):
    def setUp(self):
        # 검사마다 새 임시 폴더를 하네스 집으로 쓴다. 검사가 띄우는 명령도 이 값을 물려받는다.
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(mock.patch.dict(os.environ, {"CLONAMIC_HARNESS_HOME": str(self.home)}))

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
        for host in HOSTS:
            for grade, models in table["grades"].items():
                self.assertEqual(len(models), len(table["slots"]), grade)
                self.assertLessEqual(set(models), set(host["models"]), grade)
            self.assertLessEqual({slot["effort"] for slot in table["slots"]}, set(host["effort"]))
            self.assertLessEqual(set(host["effort"].values()), set(host["effort-values"]))

    def test_mapping_follows_the_grade(self):
        table = json.loads((COMMON / "grades.json").read_text(encoding="utf-8"))
        for host in HOSTS:
            skill = package(host) / "skills" / "clonamic-harness-grades"
            # 스킬에 적힌 명령 그대로, 스킬 폴더에서 돌린다.
            plain, with_grade = re.findall(r"^python3 -I .+$", (skill / "SKILL.md").read_text(encoding="utf-8"), re.M)

            def run(command):
                result = subprocess.run(command, shell=True, cwd=skill, capture_output=True, timeout=30)
                self.assertEqual(result.returncode, 0, result.stderr.decode())
                first, _, *rest = result.stdout.decode().splitlines()
                return first, rest[3:]

            def rows(grade):
                return [
                    f"| {slot['name']} | {slot['role']} | {model} → {host['models'][model]} | {slot['effort']} → {host['effort'][slot['effort']]} |"
                    for slot, model in zip(table["slots"], table["grades"][grade], strict=True)
                ]

            asked = re.search(r"--grade (\S+)", with_grade)[1]
            self.assertNotEqual(asked, table["default"])
            self.assertEqual(run(plain), (f"등급: {table['default']} (기본값. 설정 파일이 없다)", rows(table["default"])))
            self.assertEqual(run(with_grade), (f"등급: {asked} (세션 등급)", rows(asked)))
            # 설정 파일의 등급은 기본값보다 앞서고, 세션 등급은 설정 파일보다 앞선다. 접두어가 없어도 읽는다.
            (self.home / "harness.json").write_text('{"grade": "lite"}', encoding="utf-8")
            self.assertEqual(run(plain), ("등급: harness-lite (설정 파일)", rows("harness-lite")))
            self.assertEqual(run(with_grade), (f"등급: {asked} (세션 등급)", rows(asked)))
            # 설정 파일이 깨졌거나 모르는 등급이면 기본값으로 물러서고 그렇게 적는다.
            for broken in ("not json", '{"grade": "ultra"}', "[]"):
                (self.home / "harness.json").write_text(broken, encoding="utf-8")
                self.assertRegex(run(plain)[0], rf"\A등급: {table['default']} \(기본값\. 설정 파일")
            wrong = subprocess.run(plain + " --grade ultra", shell=True, cwd=skill, capture_output=True, timeout=30)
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
        planned = set(POINTER.findall(PLAN.read_text(encoding="utf-8"))) if PLAN.exists() else set()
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
            missing = sorted(f"{by}: {p}" for p, by in pointed.items() if not (plugin / p).is_file() and p not in planned)
            self.assertEqual(missing, [], "가리키는 파일이 없다")


if __name__ == "__main__":
    unittest.main(verbosity=2)
