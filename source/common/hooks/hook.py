"""clonamic-harness-common의 훅. 첫 인자로 네 가지 일 가운데 하나를 고른다.

session-start  상시 글을 컨텍스트에 넣는다.
prompt-submit  "답은 한국어" 한 줄을 넣는다.
stop           마지막 답(코드 블록 뺀 것)이 20자 이상인데 한글이 없으면 다시 쓰게 한다.
               그렇게 다시 쓴 답은 통과시켜서 끝없이 돌지 않게 한다.
question-card  질문 카드의 질문, 선택지 제목과 설명에 한글이 없으면 막는다.

꾸러미를 만들 때 적어 둔 host.json을 읽어 그 환경의 모양으로 돌려준다.
훅이 고장 나도 사용자의 작업은 막지 않는다. 오류는 모두 통과(0)다.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HANGUL = re.compile(r"[가-힣ㄱ-ㅎㅏ-ㅣ]")
FENCE = re.compile(r"```.*?```", re.S)
TURN_LINE = "답은 한국어로 쓴다."
BLOCK = 2

# 넣을 글을 감싸는 모양. 환경이 늘면 hosts/에 모양 이름을 적고 여기에 한 줄을 더한다.
CONTEXT_SHAPES = {
    "hookSpecificOutput.additionalContext": lambda event, text: {
        "hookSpecificOutput": {"hookEventName": event, "additionalContext": text}
    },
}


def context(mode, text):
    host = json.loads((ROOT / "host.json").read_bytes())
    shape = CONTEXT_SHAPES[host["context_shape"]]
    sys.stdout.write(json.dumps(shape(host["events"][mode], text)))
    return 0


def block(reason):
    sys.stderr.buffer.write((reason + "\n").encode("utf-8"))
    return BLOCK


def stop(data):
    if data.get("stop_hook_active"):
        return 0
    prose = FENCE.sub("", data.get("last_assistant_message") or "").strip()
    if len(prose) >= 20 and not HANGUL.search(prose):
        return block("마지막 답에 한국어가 없다. 같은 내용을 한국어로 다시 써라.")
    return 0


def question_card(data):
    bad = []
    for i, question in enumerate(data["tool_input"].get("questions") or [], 1):
        if not HANGUL.search(question.get("question") or ""):
            bad.append(f"질문 {i}")
        for j, option in enumerate(question.get("options") or [], 1):
            for key, name in (("label", "제목"), ("description", "설명")):
                if option.get(key) and not HANGUL.search(option[key]):
                    bad.append(f"질문 {i} 선택지 {j} {name}")
    if bad:
        return block("질문 카드는 한국어로 다시 써라. 한글이 없는 곳: " + ", ".join(bad))
    return 0


def run(mode):
    if mode == "session-start":
        return context(mode, (ROOT / "always-on.md").read_text(encoding="utf-8"))
    if mode == "prompt-submit":
        return context(mode, TURN_LINE)
    if mode == "stop":
        return stop(json.loads(sys.stdin.buffer.read()))
    if mode == "question-card":
        return question_card(json.loads(sys.stdin.buffer.read()))
    return 0


if __name__ == "__main__":
    try:
        code = run(sys.argv[1] if len(sys.argv) > 1 else "")
    except Exception:
        code = 0
    sys.exit(code)
