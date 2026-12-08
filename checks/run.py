"""하네스 검사. 명령 하나로 전부 돈다.

    python3.14 checks/run.py

1. source/에 실제 모델 이름, 도구 이름, 환경 이름이 나오면 실패한다. 이름 목록은 hosts/에서 읽는다.
2. 꾸러미를 다시 만든 결과가 dist/와 다르면 실패한다.
3. 상시 글이 4천 자를 넘으면 실패한다.
4. dist/의 훅을 hosts/에 적힌 명령 그대로 돌려서, 적힌 모양으로 돌려주지 않으면 실패한다.
"""
import filecmp
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COMMON = ROOT / "source" / "common"
HOSTS = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((ROOT / "hosts").glob("*.json"))]
ALWAYS_ON_LIMIT = 4000
KOREAN = "다 고쳤어. 확인하지 못한 건 없어."
ENGLISH = "All three items are done and verified."
FENCED = "```text\n" + ENGLISH + "\n```"


def package(host):
    return ROOT / "dist" / host["host"] / json.loads((COMMON / "plugin.json").read_text(encoding="utf-8"))["name"]


def files(root):
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file())


def hook(plugin, mode, payload, host=None):
    stdin = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
    if host is None:
        command = [sys.executable, str(plugin / "hooks" / "hook.py"), mode]
        return subprocess.run(command, input=stdin, capture_output=True, timeout=30)
    # 환경이 실제로 돌리는 명령 그대로 돌린다. 명령 속 ${이름}은 꾸러미 폴더다.
    command = host["hooks"]["command"].replace("{mode}", mode)
    env = {**os.environ, **{name: str(plugin) for name in re.findall(r"\$\{(\w+)\}", command)}}
    return subprocess.run(command, shell=True, env=env, input=stdin, capture_output=True, timeout=30)


def walk(data, shape):
    for key in shape.split("."):
        data = data[key]
    return data


def stop(message, active=False):
    return {"stop_hook_active": active, "last_assistant_message": message}


def card(question, label, description):
    option = {"label": label, "description": description}
    return {"tool_input": {"questions": [{"question": question, "options": [option]}]}}


class Checks(unittest.TestCase):
    def test_source_uses_common_names_only(self):
        tools, names = set(), set()  # names는 모델 이름과 환경 이름이고 대소문자를 가리지 않는다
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
            subprocess.run(build, check=True, capture_output=True)
            fresh, dist = Path(tmp), ROOT / "dist"
            self.assertEqual(files(dist), files(fresh), "dist/의 파일 목록이 새로 만든 것과 다르다")
            _, differ, errors = filecmp.cmpfiles(dist, fresh, files(fresh), shallow=False)
            self.assertEqual(differ + errors, [], "dist/의 내용이 새로 만든 것과 다르다")

    def test_always_on_fits_the_limit(self):
        length = len((COMMON / "always-on.md").read_text(encoding="utf-8"))
        self.assertLessEqual(length, ALWAYS_ON_LIMIT, f"상시 글이 {length}자다")

    def test_hook_returns_the_host_shape(self):
        for host in HOSTS:
            hooks, plugin = host["hooks"], package(host)
            always_on = (plugin / "always-on.md").read_text(encoding="utf-8")
            for mode in ("session-start", "prompt-submit"):
                with self.subTest(host=host["host"], mode=mode):
                    result = hook(plugin, mode, {}, host)
                    self.assertEqual(result.returncode, 0)
                    output = json.loads(result.stdout)
                    text = walk(output, hooks["context_shape"])
                    if mode == "session-start":
                        self.assertEqual(text, always_on)
                    else:
                        self.assertRegex(text, r"\A[^\n]*한국어[^\n]*\Z", "매 턴 글은 한 줄이다")
                    if "hookSpecificOutput" in output:
                        self.assertEqual(output["hookSpecificOutput"]["hookEventName"], hooks["events"][mode]["event"])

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
                    self.assertEqual(bool(re.search("[가-힣]", result.stderr.decode())), blocked)

    def test_hook_passes_when_it_breaks(self):
        # source/의 훅 옆에는 host.json이 없다. 꾸러미가 깨진 경우와 같다.
        cases = [(COMMON, "session-start", {}), (COMMON, "prompt-submit", {})]
        for host in HOSTS:
            cases += [(package(host), mode, payload) for mode, payload in (("stop", b"not json"), ("question-card", {}), ("unknown", {}))]
        for plugin, mode, payload in cases:
            with self.subTest(plugin=plugin.name, mode=mode):
                result = hook(plugin, mode, payload)
                self.assertEqual((result.returncode, result.stdout), (0, b""))


if __name__ == "__main__":
    unittest.main(verbosity=2)
