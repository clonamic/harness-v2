"""clonamic-harness-common의 훅. 첫 인자로 네 가지 일 가운데 하나를 고른다.

session-start  상시 글을 컨텍스트에 넣는다.
prompt-submit  "답은 한국어, 반말에는 반말" 한 줄을 넣는다.
stop           마지막 답(코드 블록 뺀 것)이 20자 이상인데 한글이 없으면 다시 쓰게 한다.
               그렇게 다시 쓴 답은 통과시켜서 끝없이 돌지 않게 한다.
question-card  질문 카드의 질문과 선택지에 한글이 없으면 막는다. 선택지는 글 하나이거나 제목과 설명의 묶음이다.

입력의 필드 이름, 글을 넣는 모양, 막는 방법은 환경마다 다르다. 그 약속은 옆의 host.py가 꾸러미의 host.json에서 읽는다.
환경이 늘어도 이 파일은 그대로다.
훅이 고장 나도 사용자의 작업은 막지 않는다. 오류는 모두 통과(0)다.
"""
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # 꾸러미 폴더에 __pycache__를 남기지 않는다
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
HANGUL = re.compile(r"[가-힣ㄱ-ㅎㅏ-ㅣ]")
FENCE = re.compile(r"```.*?```", re.S)
TURN_LINE = "답은 한국어로 쓴다. 사용자가 반말이면 반말로 답한다."


def stop(host):
    if host.read("already-blocked"):
        return host.idle()
    prose = FENCE.sub("", host.read("last-answer") or "").strip()
    if len(prose) >= 20 and not HANGUL.search(prose):
        return host.block("마지막 답에 한국어가 없다. 같은 내용을 한국어로 다시 써라.")
    return host.idle()


def question_card(host):
    bad = []
    for i, question in enumerate(host.read("tool-input").get("questions") or [], 1):
        if not HANGUL.search(question.get("question") or ""):
            bad.append(f"질문 {i}")
        for j, option in enumerate(question.get("options") or [], 1):
            parts = {"": option} if isinstance(option, str) else {" 제목": option.get("label"), " 설명": option.get("description")}
            bad += [f"질문 {i} 선택지 {j}{name}" for name, text in parts.items() if text and not HANGUL.search(text)]
    if bad:
        return host.block("질문 카드는 한국어로 다시 써라. 한글이 없는 곳: " + ", ".join(bad))
    return host.idle()


def run(host):
    if not host.active():
        return host.idle()
    if host.mode == "session-start":
        return host.inject((ROOT / "always-on.md").read_text(encoding="utf-8"))
    if host.mode == "prompt-submit":
        return host.inject(TURN_LINE)
    if host.mode == "stop":
        return stop(host)
    if host.mode == "question-card":
        return question_card(host)
    return 0


if __name__ == "__main__":
    try:
        sys.path.insert(0, str(HERE))  # 훅 명령의 -I는 이 폴더를 모듈 찾는 길에 넣지 않는다
        from host import Host

        code = run(Host(sys.argv[1] if len(sys.argv) > 1 else ""))
    except Exception:
        code = 0
    sys.exit(code)
