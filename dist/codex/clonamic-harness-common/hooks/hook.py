"""clonamic-harness-common의 훅. 첫 인자로 네 가지 일 가운데 하나를 고른다.

session-start  상시 글을 컨텍스트에 넣는다.
prompt-submit  "답은 한국어 존댓말로 쓴다." 한 줄을 넣는다.
stop           마지막 답에서 코드, 링크 주소, 경로를 뺀 글자가 20자 이상인데 한글이 그 30%에 못 미치면 다시 쓰게 한다.
               영어 문장에 한국어 낱말 몇 개가 섞인 답도 걸린다.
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
LATIN = re.compile(r"[A-Za-z]")
FENCE = re.compile(r"```.*?```", re.S)
# 글자를 셀 때 빼는 것: 인라인 코드, 마크다운 링크의 주소, URL, 경로처럼 / 나 \ 가 든 낱말
NOT_PROSE = re.compile(r"`[^`\n]*`|\]\([^)\s]*\)|\b[a-z][a-z0-9+.-]*://\S+|\S*[/\\]\S*")
KOREAN_SHARE = 0.3  # 한글 / (한글 + 라틴 글자)가 이보다 낮으면 막는다. 한국어 답 203개는 모두 0.82 이상, 영어 답 둘은 0.02 이하였다
TURN_LINE = "답은 한국어 존댓말로 쓴다."


def stop(host):
    if host.read("already-blocked"):
        return host.idle()
    prose = NOT_PROSE.sub("", FENCE.sub("", host.read("last-answer") or ""))
    hangul, latin = len(HANGUL.findall(prose)), len(LATIN.findall(prose))
    if hangul + latin >= 20 and hangul < KOREAN_SHARE * (hangul + latin):
        return host.block("마지막 답이 한국어가 아니다. 같은 내용을 한국어로 다시 써라.")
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
