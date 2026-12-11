"""훅이 환경과 주고받는 약속. 플러그인마다 있는 hook.py가 함께 쓴다.

원본은 source/shared/ 아래 하나이고, 꾸러미를 만들 때 플러그인마다 hooks/ 폴더에 들어간다.
환경마다 다른 것은 꾸러미의 host.json에서 읽는다. 거기 없는 것은 아래에 적은 기본 동작이다.
환경 이름은 여기에 없다. 환경이 늘어도 이 파일은 그대로다.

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
"""
import json
import sys
from functools import cached_property
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INPUT = {  # 공통 이름 → host.json에 없을 때 읽는 필드
    "prompt": "prompt",  # 사용자가 보낸 글
    "session": "session_id",  # 세션을 가르는 열쇠
    "already-blocked": "stop_hook_active",  # 참이면 이 턴의 끝 검사가 이미 한 번 막았다
    "last-answer": "last_assistant_message",  # 마지막 답
    "tool-input": "tool_input",  # 도구 호출의 인자
}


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


class Host:
    """이번에 돈 훅 하나. 입력을 공통 이름으로 읽고, 결과를 그 환경의 모양으로 낸다."""

    def __init__(self, mode):
        self.mode = mode
        self.facts = json.loads((ROOT / "host.json").read_bytes())

    @cached_property
    def data(self):
        # 입력은 쓸 때 읽는다. 글을 넣기만 하는 모드는 입력이 없어도 돈다.
        return json.loads(sys.stdin.buffer.read())

    def fact(self, key):
        return self.facts.get(key, {}).get(self.mode)

    def active(self):
        """이 모드가 지금 동작할 차례인가."""
        pair = self.fact("main-only")
        if pair and dig(self.data, pair[0]) != dig(self.data, pair[1]):
            return False
        return all(dig(self.data, field) == value for field, value in (self.fact("when") or {}).items())

    def read(self, name):
        how = (INPUT | self.facts.get("input", {}))[name]
        if isinstance(how, str):
            return dig(self.data, how)
        return last_line(dig(self.data, how["transcript"]), how["where"], how["text"])

    def write(self, shape, text):
        sys.stdout.write(json.dumps(shape).replace('"{text}"', json.dumps(text)))
        return 0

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
        out = self.fact("idle")
        if out is not None:
            sys.stdout.write(json.dumps(out))
        return 0
