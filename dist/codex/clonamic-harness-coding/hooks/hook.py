"""clonamic-harness-coding의 훅. 사용자가 글을 보낼 때마다 돈다.

prompt-submit  사용자의 글이 clonamic-mode 명령이면 낱말(on, off, 등급)을 읽어 이 세션의 상태를 바꾸고
               상태 한 줄을 넣는다. 켜져 있는 동안에는 매 턴 상태 한 줄(켜짐, 등급, 색인의 위치)을 넣는다.
               꺼져 있으면 아무것도 넣지 않는다.

상태는 <하네스 집>/harness/sessions/<세션 id>.json이다. 파일이 있으면 켜진 것이다.
하네스 집은 CLONAMIC_HARNESS_HOME, 없으면 ~/.clonamic이다.
상태를 쓰는 것은 이 훅뿐이고, 훅은 사용자의 글만 읽는다. 그래서 AI는 스스로 켜지 못한다.
입력의 필드 이름과 글을 넣는 모양은 환경마다 다르다. 그 약속은 옆의 host.py가 꾸러미의 host.json에서 읽는다.
훅이 고장 나도 사용자의 작업은 막지 않는다. 오류는 모두 통과(0)다.
"""
import json
import os
import re
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True  # 꾸러미 폴더에 __pycache__를 남기지 않는다
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
HOME = Path(os.environ.get("CLONAMIC_HARNESS_HOME") or Path.home() / ".clonamic")
SESSIONS = HOME / "harness" / "sessions"
STALE = 30 * 24 * 3600  # 이만큼 쓰이지 않은 세션의 상태는 지운다
GRADES = ("max", "high", "std", "lite")
MENTION = re.compile(r"clonamic-mode(?![A-Za-z0-9_-])", re.I)
# 글 전체가 명령일 때만 맞는다. 스킬을 부르는 기호는 환경마다 달라서 /와 $를 다 받고, 없어도 받는다.
COMMAND = re.compile(r"\s*[/$]?(?:[\w-]+:)?clonamic-mode(?:\s+(.*))?", re.S | re.I)
USAGE = "쓸 수 있는 낱말은 on, off, max, high, std, lite다."
USER_ONLY = 'clonamic-mode는 사용자가 "clonamic-mode on"이나 "clonamic-mode off"를 직접 쳐야 바뀐다. AI는 켜거나 끌 수 없다.'
READ_FIRST = "색인의 내용이 지금 대화에 보이지 않으면 먼저 읽는다."


def parse(prompt):
    """명령이면 (할 일, 등급)을, 아니면 None을 돌려준다. 할 일은 status, on, off, bad 가운데 하나다."""
    match = COMMAND.fullmatch(prompt)
    if not match:
        return None
    words = [word.removeprefix("harness-") for word in (match[1] or "").lower().split()]
    grades = [word for word in words if word in GRADES]
    rest = [word for word in words if word not in GRADES]
    if not words:
        return "status", None
    if rest == ["off"] and not grades:
        return "off", None
    if rest in ([], ["on"]) and len(grades) <= 1:
        return "on", grades[0] if grades else None
    return "bad", None


def state_file(session):
    if not re.fullmatch(r"[\w-]{1,128}", session):  # 파일 이름으로 쓰므로 다른 글자는 받지 않는다
        raise ValueError(session)
    return SESSIONS / f"{session}.json"


def read(path):
    """켜져 있으면 상태를, 꺼져 있으면 None을 돌려준다. 읽을 때마다 파일의 시각을 새로 찍는다."""
    try:
        state = json.loads(path.read_bytes())
    except FileNotFoundError:
        return None
    os.utime(path)
    return state


def turn_on(path, grade):
    SESSIONS.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"grade": grade}), encoding="utf-8")
    for old in SESSIONS.glob("*.json"):  # 끝난 세션이 남긴 상태를 치운다
        try:
            if time.time() - old.stat().st_mtime > STALE:
                old.unlink()
        except OSError:
            pass


def status(state):
    if state is None:
        return "clonamic-mode: 꺼짐"
    grade = f"harness-{state['grade']}" if state.get("grade") else "기본값"
    return f"clonamic-mode: 켜짐 · 등급 {grade} · 색인 {ROOT / 'INDEX.md'}"


def line(host):
    """이번 턴에 넣을 한 줄. 넣을 것이 없으면 None이다."""
    prompt, path = host.read("prompt") or "", state_file(host.read("session"))
    command = parse(prompt)
    if command is None:
        state = read(path)
        if MENTION.search(prompt):
            return f"{status(state)}. {USER_ONLY}"
        return f"{status(state)} · {READ_FIRST}" if state else None
    action, grade = command
    if action == "on":
        turn_on(path, grade)
    elif action == "off":
        path.unlink(missing_ok=True)
    state = read(path)
    text = status(state)
    if action == "bad":
        return f"{text} · 낱말을 읽지 못해 바꾸지 않았다. {USAGE}"
    return f"{text} · {READ_FIRST}" if state is not None else text


def run(host):
    if host.mode != "prompt-submit":
        return
    text = line(host) if host.active() else None
    if text:
        host.inject(text)
    else:
        host.idle()


if __name__ == "__main__":
    try:
        sys.path.insert(0, str(HERE))  # 훅 명령의 -I는 이 폴더를 모듈 찾는 길에 넣지 않는다
        from host import Host

        run(Host(sys.argv[1] if len(sys.argv) > 1 else ""))
    except Exception:
        pass
    sys.exit(0)
