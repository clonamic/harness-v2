"""clonamic-harness-coding의 훅. 사용자가 글을 보낼 때마다, 그리고 파일을 고치는 도구가 끝날 때마다 돈다.

prompt-submit  사용자의 글이 clonamic-mode 명령이면 낱말(on, off, 등급)을 읽어 이 세션의 상태를 바꾸고
               상태 한 줄을 넣는다. 켜져 있는 동안에는 매 턴 상태 한 줄(켜짐, 등급, 색인의 위치)을 넣는다.
               꺼져 있으면 아무것도 넣지 않는다. 글의 한 줄이 맡기는 글의 줄(DELEGATING.md)로 시작하면 맡겨진 세션이라는 줄을 넣는다.
               맡기는 도구가 그 줄 앞에 제 머리 글을 붙여도 알아본다.
               첫 줄이 켜는 명령이고 그 아래에 글이 있으면, 켜고 아래의 글이 요청이라고 그 턴의 상태 줄에 적는다.
               하네스 집에 개인 코딩 규칙(agent_coding.md)이 있으면 켜는 턴과 맡겨진 세션의 첫 턴에 그 글을 붙이고,
               켜져 있는 동안의 상태 줄에 그 파일의 경로를 적는다. 요약 뒤에 대화에서 사라졌으면 다시 읽게 하는 길이다.
after-edit     꺼진 세션에서 문서가 아닌 파일을 처음 고쳤을 때, 답 끝에 꺼져 있다고 한 줄 알리라는 글을 넣는다.
               세션에 한 번이다. 알렸다는 표시는 <세션 id>.notified다. 고친 파일이 문서뿐이면 파일을 보지 않고,
               켜져 있으면 상태 파일 하나, 이미 알렸으면 표시 파일까지 둘이 있는지만 보고 끝난다.
               하위 에이전트의 도구 호출은 host.json의 조건(when)이 거른다. 첫 글의 한 줄이 DELEGATING.md가 정한 줄로
               시작하는 맡겨진 세션은 prompt-submit이 그 표시를 미리 남겨서 알리지 않는다.

상태는 <하네스 집>/harness/sessions/<세션 id>.json이다. 파일이 있으면 켜진 것이다.
하네스 집은 CLONAMIC_HARNESS_HOME, 없으면 ~/.clonamic이다.
상태를 쓰는 것은 이 훅뿐이고, 훅은 사용자의 글만 읽는다. 그래서 AI는 스스로 켜지 못한다.
입력의 필드 이름과 글을 넣는 모양은 환경마다 다르다. 그 약속은 옆의 host.py가 꾸러미의 host.json에서 읽는다.
훅이 고장 나도 사용자의 작업은 막지 않는다. 오류는 모두 통과(0)다. 대신 제 일을 못 했다는 것을 사용자에게 세션에 한 번 알린다
(host.py의 notice). prompt-submit은 매 턴 색인과 home.py가 있는지 먼저 본다.
이 파일은 파이썬 3.7의 문법으로 읽혀야 한다. 낮은 파이썬에서도 host.py가 알림을 낼 수 있게 하려는 것이다.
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
STALE = 30 * 24 * 3600  # 이만큼 쓰이지 않은 세션의 상태와 알린 표시는 지운다
NOTIFIED = ".notified"  # 꺼진 세션에서 알렸다는 표시의 끝. 켜짐 상태(.json)와 이름이 겹치지 않는다
DOCS = (".md", ".txt", ".rst", ".adoc")  # 고쳐도 알리지 않는 문서 파일
PATCHED = re.compile(r"^\*\*\* (?:Add File|Update File|Delete File|Move to): (.+?)\s*$", re.M)  # 패치 글에 적힌 고친 파일
GRADES = ("max", "high", "std", "lite")
DUTIES = {  # 모드마다 이 훅이 하는 일. 제 일을 못 했다고 알릴 때 빠진 것으로 적는다
    "prompt-submit": "clonamic-mode 켜고 끄기와 상태 줄",
    "after-edit": "꺼진 세션의 알림",
}
MENTION = re.compile(r"clonamic-mode(?![A-Za-z0-9_-])", re.I)
# 글 전체가 명령일 때만 맞는다. 스킬을 부르는 기호는 환경마다 달라서 /와 $를 다 받고, 없어도 받는다.
COMMAND = re.compile(r"\s*[/$]?(?:[\w-]+:)?clonamic-mode(?:\s+(.*))?", re.S | re.I)
USAGE = "쓸 수 있는 낱말은 on, off, max, high, std, lite다."
USER_ONLY = 'clonamic-mode는 사용자가 "clonamic-mode on"이나 "clonamic-mode off"를 직접 쳐야 바뀐다. AI는 켜거나 끌 수 없다.'
READ_FIRST = "색인의 내용이 지금 대화에 보이지 않으면 먼저 읽는다."
READ_BOTH = "색인과 개인 코딩 규칙의 내용이 지금 대화에 보이지 않으면 먼저 읽는다."  # 개인 코딩 규칙이 있을 때
OWN = "agent_coding.md"  # 하네스 집에 사용자가 두는 개인 코딩 규칙
OWN_HEAD = "# 사용자의 개인 코딩 규칙\n\n아래는 사용자가 `{path}`에 적어 둔 코딩 규칙이다. 코딩 하네스로 일하는 동안 사용자의 지시와 똑같이 따른다."
REQUEST = "명령 줄 아래의 글은 사용자의 요청이다. 색인을 먼저 다 읽고, 그 뒤에 새로 받은 요청처럼 다룬다. 의도 줄, 시작 확인, 플레이북 고르기가 그대로 걸린다."
# 맡겨진 세션의 줄. DELEGATING.md가 정한 꼴이다. 맡기는 도구가 그 앞에 제 머리 글을 붙이기도 해서,
# 글의 어느 줄이든 줄의 처음에 있으면 알아본다. 줄 가운데에 인용한 것은 아니다.
DELEGATE = re.compile(r"^[ \t]*Read .+/worker\.md\b.*? before anything else\.", re.M)
# 맡겨진 세션의 첫 턴에 넣는 줄. worker.md에 같은 뜻을 적어도 고칠 파일이 여럿이면 의도 줄을 쓰고 기다리던 것을 막는다
DELEGATED = (
    "This session was started by another agent: its kickoff points to worker.md. "
    "Under the common rules it is 다른 에이전트가 맡긴 일. Write no 의도 줄 and wait for no 승인, however many files change. "
    "Hand back only at the two gates worker.md names."
)
NOTICE = (
    "clonamic-mode is off in this session, and you just changed code. "
    "At the very end of this turn's final reply, add this one line once, exactly as written, and ask nothing about it: "
    "코딩 하네스(clonamic-mode)는 꺼져 있습니다. 켜려면 clonamic-mode on을 쳐 주세요. "
    "Do not add it to any later reply."
)


def words(text):
    """명령 이름 뒤의 낱말을 (할 일, 등급)으로 읽는다. 할 일은 status, on, off, bad 가운데 하나다."""
    said = [word.removeprefix("harness-") for word in text.lower().split()]
    grades = [word for word in said if word in GRADES]
    rest = [word for word in said if word not in GRADES]
    if not said:
        return "status", None
    if rest == ["off"] and not grades:
        return "off", None
    if rest in ([], ["on"]) and len(grades) <= 1:
        return "on", grades[0] if grades else None
    return "bad", None


def parse(prompt):
    """명령이면 (할 일, 등급, 요청이 딸렸는가)를, 아니면 None을 돌려준다.

    글 전체가 명령이면 그 낱말을 읽는다. 첫 줄만 켜는 명령이고 그 아래에 다른 글이 있으면, 켜고 아래의 글을 요청으로 친다.
    끄는 명령과 상태를 묻는 명령은 요청을 받지 않는다. 같은 줄에 말이 붙은 것도 받지 않는다.
    """
    match = COMMAND.fullmatch(prompt)
    if not match:
        return None
    action, grade = words(match[1] or "")
    if action != "bad":
        return action, grade, False
    head, _, below = prompt.strip().partition("\n")
    first = COMMAND.fullmatch(head)
    action, grade = words(first[1] or "") if first else ("bad", None)
    # 아래의 글이 명령 낱말뿐이면("on" 아래에 "off") 요청이 아니라 읽지 못한 명령이다.
    asks = any(words(word)[0] == "bad" for word in below.split())
    if action == "on" and asks:
        return "on", grade, True
    return "bad", None, False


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


def tidy():
    """끝난 세션이 남긴 상태와 알린 표시를 치운다."""
    for old in [*SESSIONS.glob("*.json"), *SESSIONS.glob(f"*{NOTIFIED}")]:
        try:
            if time.time() - old.stat().st_mtime > STALE:
                old.unlink()
        except OSError:
            pass


def turn_on(path, grade):
    SESSIONS.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"grade": grade}), encoding="utf-8")
    tidy()


def own():
    """개인 코딩 규칙 파일. 없으면 None이다."""
    path = HOME / OWN
    return path if path.is_file() else None


def status(state):
    if state is None:
        return "clonamic-mode: 꺼짐"
    grade = f"harness-{state['grade']}" if state.get("grade") else "기본값"
    return f"clonamic-mode: 켜짐 · 등급 {grade} · 색인 {ROOT / 'INDEX.md'}" + (f" · 개인 코딩 규칙 {own()}" if own() else "")


def read_first():
    return READ_BOTH if own() else READ_FIRST


def with_own(host, text):
    """개인 코딩 규칙이 있으면 그 글을 text 뒤에 붙인다. 이 환경의 한도를 넘지 않게 줄인다. home.py가 없으면 붙이지 않는다."""
    try:
        import home
    except Exception:  # check()가 알린다
        return text

    block = home.personal(OWN, OWN_HEAD, lambda block: host.fits(f"{text}\n\n{block}"))
    return f"{text}\n\n{block}" if block else text


def line(host):
    """이번 턴에 넣을 한 줄. 넣을 것이 없으면 None이다."""
    prompt, path = host.read("prompt") or "", state_file(host.read("session"))
    if DELEGATE.search(prompt):  # 맡겨진 세션에는 꺼짐 알림 대신 맡겨진 일이라는 줄을 넣는다. 규칙은 worker.md로 걸려 있다
        SESSIONS.mkdir(parents=True, exist_ok=True)
        path.with_suffix(NOTIFIED).touch()
        return with_own(host, DELEGATED)
    command = parse(prompt)
    if command is None:
        state = read(path)
        if MENTION.search(prompt):
            return f"{status(state)}. {USER_ONLY}"
        return f"{status(state)} · {read_first()}" if state else None
    action, grade, request = command
    if action == "on":
        turn_on(path, grade)
    elif action == "off":
        path.unlink(missing_ok=True)
    state = read(path)
    text = status(state)
    if action == "bad":
        return f"{text} · 낱말을 읽지 못해 바꾸지 않았다. {USAGE}"
    if state is None:
        return text
    text = f"{text} · {read_first()}" + (f" {REQUEST}" if request else "")
    return with_own(host, text) if action == "on" else text


def edited(given):
    """도구 인자에 적힌 고친 파일들. 경로를 바로 받는 도구와 패치 글을 받는 도구가 있다."""
    given = given if isinstance(given, dict) else {}
    paths = [given[key] for key in ("file_path", "notebook_path") if isinstance(given.get(key), str)]
    patch = given.get("command")
    return paths + (PATCHED.findall(patch) if isinstance(patch, str) else [])


def notice(host):
    """꺼진 세션에서 문서가 아닌 파일을 처음 고쳤으면 알리라는 글을, 아니면 None을 돌려준다."""
    if all(path.lower().endswith(DOCS) for path in edited(host.read("tool-input"))):  # 고친 파일이 없거나 문서뿐이다
        return None
    path = state_file(host.read("session"))
    mark = path.with_suffix(NOTIFIED)
    if path.exists() or mark.exists():  # 켜져 있거나 이미 알렸다
        return None
    SESSIONS.mkdir(parents=True, exist_ok=True)
    mark.touch()
    tidy()
    return NOTICE


def check(host):
    """켜고 끄는 데 쓰는 파일이 있는지 본다. 없으면 알릴 것을 남긴다. 상태 줄은 그래도 넣는다."""
    if not (ROOT / "INDEX.md").is_file():
        host.missing("INDEX.md", "clonamic-mode를 켜도 읽을 색인이 없습니다.")
    try:
        import home  # noqa: F401
    except Exception:
        host.missing("hooks/home.py", "clonamic-mode를 켜는 턴에 개인 코딩 규칙이 들어가지 않습니다.")


def run(host):
    if host.mode not in ("prompt-submit", "after-edit"):
        return
    if host.mode == "prompt-submit":
        check(host)
    say = line if host.mode == "prompt-submit" else notice
    text = say(host) if host.active() else None
    if text:
        host.inject(text)
    else:
        host.idle()


if __name__ == "__main__":
    try:
        sys.path.insert(0, str(HERE))  # 훅 명령의 -I는 이 폴더를 모듈 찾는 길에 넣지 않는다
        from host import main
    except Exception:  # host.py가 없거나 깨졌다. 알릴 길이 없어서 조용히 통과한다
        sys.exit(0)
    sys.exit(main(run, DUTIES) or 0)
