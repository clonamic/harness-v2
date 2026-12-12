"""훅이 환경과 주고받는 약속. 플러그인마다 있는 hook.py가 함께 쓴다.

원본은 source/shared/ 아래 하나이고, 꾸러미를 만들 때 플러그인마다 hooks/ 폴더에 들어간다.
환경마다 다른 것은 꾸러미의 host.json과 notice.json에서 읽는다. 거기 없는 것은 아래에 적은 기본 동작이다.
환경 이름은 여기에 없다. 환경이 늘어도 이 파일은 그대로다.

host.json
    context[모드]    글을 넣을 때 표준 출력에 내는 모양. 글이 들어갈 자리에 "{text}"가 있다.
    block[모드]      막을 때 표준 출력에 내는 모양. 없으면 까닭을 표준 오류에 쓰고 2로 끝낸다.
    idle[모드]       아무것도 하지 않을 때 표준 출력에 내는 것. 없으면 아무것도 내지 않는다.
    when[모드]       입력의 이 필드들이 이 값일 때만 동작한다. 없으면 늘 동작한다.
    main-only[모드]  입력의 이 두 필드가 같을 때만 동작한다. 하위 에이전트의 대화에서 도는 훅을 거른다.
    always-on        상시 글을 훅이 아니라 규칙 파일로 읽는 환경에서, 그 파일의 꾸러미 안 경로. 없으면 훅이 always-on.md를 넣는다.
    inject-limit     훅이 한 번에 넣는 글의 한도. {"chars": 수}나 {"bytes": 수}다. 없으면 1만 바이트로 본다.
    input            입력에서 읽을 필드의 이름. 점으로 이으면 안쪽 필드다. 없는 이름은 INPUT의 것을 쓴다.
                     값이 묶음이면 대화 기록 파일(한 줄이 JSON 하나)에서 읽는다. transcript 필드가 가리키는 파일에서
                     where와 같은 값을 갖고 text 필드가 비지 않은 마지막 줄의 text다.

notice.json  훅이 제 일을 못 했다고 사용자에게 알리는 약속. host.json이 깨져도 알릴 수 있게 따로 둔다.
    plugin           플러그인 이름. 알림의 머리와, 알렸다는 표시의 이름에 쓴다.
    modes            이 꾸러미가 거는 모드. 파이썬이 낮거나 host.json이 깨졌을 때 빠지는 일을 적는 데 쓴다.
    notice[모드]     알림을 낼 때 표준 출력에 더하는 모양. 묶음은 합치고 목록은 뒤에 붙인다. 없는 모드는 알리지 않는다.
    input            host.json의 input과 같다. host.json이 깨졌을 때 세션 id를 읽는 데 쓴다.

알림은 세션에 한 번, 플러그인마다다. 알렸다는 표시는 <하네스 집>/harness/sessions/<세션 id>.<플러그인>.warned이고 30일 뒤에 지운다.
막는 출력(종료 코드 2)과 함께는 알리지 않는다. 그때는 표시를 남기지 않아서 다음 훅이 알린다.

이 파일과 hook.py는 파이썬 3.7의 문법과 표준 라이브러리로 읽힌다. 하한(LOWEST)보다 낮은 파이썬에서도 알림까지는 닿게 하려는 것이다.
"""
import json
import os
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOWEST = (3, 9)  # 훅과 스크립트가 도는 가장 낮은 파이썬. 문서에 적은 하한과 같다
HOME = Path(os.environ.get("CLONAMIC_HARNESS_HOME") or Path.home() / ".clonamic")
SESSIONS = HOME / "harness" / "sessions"
STALE = 30 * 24 * 3600  # 이만큼 지난 알린 표시는 지운다
WARNED = ".warned"
INPUT = {  # 공통 이름 → host.json에 없을 때 읽는 필드
    "prompt": "prompt",  # 사용자가 보낸 글
    "session": "session_id",  # 세션을 가르는 열쇠
    "already-blocked": "stop_hook_active",  # 참이면 이 턴의 끝 검사가 이미 한 번 막았다
    "last-answer": "last_assistant_message",  # 마지막 답
    "tool-input": "tool_input",  # 도구 호출의 인자
}
REINSTALL = "플러그인을 지우고 다시 설치해 주세요."


def too_old(version):
    """그 파이썬이 하한보다 낮은가. version은 sys.version_info처럼 앞의 두 수가 판 번호다."""
    return tuple(version[:2]) < LOWEST


def dig(data, path):
    """점으로 이은 이름을 따라 안쪽 값을 꺼낸다. 길이 끊기면 None이다."""
    for key in path.split("."):
        data = data.get(key) if isinstance(data, dict) else None
    return data


def last_line(path, where, text):
    """대화 기록 파일에서 where와 같은 값을 갖고 text가 비지 않은 마지막 줄의 text. 없으면 None이다."""
    found = None
    with open(path, encoding="utf-8") as file:
        for line in file:
            try:
                row = json.loads(line)
            except ValueError:  # 쓰는 중인 줄
                continue
            if all(row.get(key) == value for key, value in where.items()) and row.get(text):
                found = row[text]
    return found


def fill(shape, text):
    """모양의 "{text}" 자리에 글을 채운다."""
    return json.loads(json.dumps(shape).replace('"{text}"', json.dumps(text)))


def merge(base, extra):
    """두 출력을 합친다. 묶음은 열쇠마다 합치고, 목록은 뒤에 붙이고, 나머지는 뒤의 것을 쓴다."""
    if isinstance(base, dict) and isinstance(extra, dict):
        out = dict(base)
        for key, value in extra.items():
            out[key] = merge(out[key], value) if key in out else value
        return out
    if isinstance(base, list) and isinstance(extra, list):
        return base + extra
    return extra


def read_json(path):
    """JSON 묶음 파일. 없거나 깨졌으면 None이다."""
    try:
        data = json.loads(path.read_bytes())
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


class Host:
    """이번에 돈 훅 하나. 입력을 공통 이름으로 읽고, 결과를 그 환경의 모양으로 낸다. 제 일을 못 한 것은 모았다가 한 번 알린다."""

    def __init__(self, mode):
        self.mode = mode
        self.notes = []
        self.off = False  # 이번 차례가 아니라서 아무것도 하지 않는다. 그때는 알리지도 않는다
        self.alarm = read_json(ROOT / "notice.json") or {}
        self.plugin = self.alarm.get("plugin") or ROOT.name
        facts = read_json(ROOT / "host.json")
        self.broken = facts is None  # 환경과의 약속을 모른다. 제 일은 못 하고 알리기만 한다
        self.facts = facts or {"input": self.alarm.get("input", {})}
        self._data = None

    @property
    def data(self):
        # 입력은 쓸 때 읽는다. 글을 넣기만 하는 모드는 입력이 없어도 돈다.
        if self._data is None:
            self._data = json.loads(sys.stdin.buffer.read())
        return self._data

    def fact(self, key):
        return self.facts.get(key, {}).get(self.mode)

    def active(self):
        """이 모드가 지금 동작할 차례인가."""
        pair = self.fact("main-only")
        mine = not (pair and dig(self.data, pair[0]) != dig(self.data, pair[1]))
        mine = mine and all(dig(self.data, field) == value for field, value in (self.fact("when") or {}).items())
        self.off = not mine
        return mine

    def read(self, name):
        how = dict(INPUT, **self.facts.get("input", {}))[name]
        if isinstance(how, str):
            return dig(self.data, how)
        return last_line(dig(self.data, how["transcript"]), how["where"], how["text"])

    def warn(self, text):
        """제 일을 다 못 했다는 것을 한 줄 남긴다. 나갈 때 한 번에 알린다."""
        if text not in self.notes:
            self.notes.append(text)

    def missing(self, name, lost):
        """꾸러미 파일이 없거나 깨졌다. lost는 그래서 빠진 일이다."""
        self.warn(f"꾸러미 파일이 없거나 깨졌습니다({name}). {lost} {REINSTALL}")

    def send(self, data=None):
        """표준 출력에 낸다. 알릴 것이 있으면 그 환경의 알림 모양을 더한다."""
        notice = self.notice()
        if notice is not None:
            data = notice if data is None else merge(data, notice)
        if data is not None:
            sys.stdout.write(json.dumps(data))
        return 0

    def notice(self):
        """이번에 낼 알림의 출력. 알릴 것이 없거나, 이 모드에 알릴 길이 없거나, 이 세션에 이미 알렸으면 None이다."""
        shape = (self.alarm.get("notice") or {}).get(self.mode)
        if not self.notes or shape is None or self.off:
            return None
        try:
            session = self.read("session")
        except Exception:  # 입력을 읽지 못했다. 세션을 모르니 한데 묶어 한 번만 알린다
            session = None
        key = session if isinstance(session, str) and re.fullmatch(r"[\w-]{1,128}", session) else "unknown"
        mark = SESSIONS / f"{key}.{self.plugin}{WARNED}"
        try:
            if mark.exists():
                return None
            SESSIONS.mkdir(parents=True, exist_ok=True)
            mark.touch()
            for old in SESSIONS.glob(f"*{WARNED}"):
                if time.time() - old.stat().st_mtime > STALE:
                    old.unlink()
        except OSError:  # 표시를 남기지 못하면 되풀이될 수 있어서 알리지 않는다
            return None
        return fill(shape, f"clonamic 하네스({self.plugin}): " + " ".join(self.notes))

    def write(self, shape, text):
        return self.send(fill(shape, text))

    def inject(self, text):
        return self.write(self.facts["context"][self.mode], text)

    def fits(self, text):
        """그 글을 넣어도 이 환경의 한도 안인가."""
        (unit, most), = (self.facts.get("inject-limit") or {"bytes": 10000}).items()
        return (len(text.encode("utf-8")) if unit == "bytes" else len(text)) <= most

    def block(self, reason):
        shape = self.fact("block")
        if shape:
            return self.write(shape, reason)
        sys.stderr.buffer.write((reason + "\n").encode("utf-8"))
        return 2

    def idle(self):
        return self.send(self.fact("idle"))


def main(run, duties):
    """hook.py의 진입점. run(host)이 제 일을 한다. duties는 모드마다 그 훅이 하는 일의 이름이다.

    사용자의 작업은 막지 않는다. 무슨 일이 있어도 종료 코드는 run이 막을 때의 2가 아니면 0이다.
    """
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        host = Host(mode)
    except Exception:
        return 0
    try:
        lost = "이 세션에서 빠지는 것: " + ", ".join(duties[name] for name in host.alarm.get("modes", [mode]) if name in duties) + "."
        if too_old(sys.version_info):
            version = ".".join(str(number) for number in sys.version_info[:2])
            host.warn(f"파이썬 {version}은 하한 {LOWEST[0]}.{LOWEST[1]}보다 낮아 훅이 돌지 않았습니다. {lost} `python3`를 {LOWEST[0]}.{LOWEST[1]} 이상으로 맞춰 주세요.")
            return host.idle()
        if host.broken:
            host.missing("host.json", lost)
            return host.idle()
        return run(host)
    except Exception as error:
        detail = f"{type(error).__name__}: {error}"[:200]
        host.warn(f"훅이 오류로 멈췄습니다({detail}). 빠진 것: {duties.get(mode, mode)}. 작업은 막지 않았습니다. 되풀이되면 {REINSTALL}")
        try:
            return host.idle()
        except Exception:
            return 0
