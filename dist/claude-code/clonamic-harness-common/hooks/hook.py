"""clonamic-harness-common의 훅. 첫 인자로 네 가지 일 가운데 하나를 고른다.

session-start  상시 글을 컨텍스트에 넣는다. 하네스 집에 개인 규칙(agent_config.md)이 있으면 그 뒤에 붙인다.
               상시 글을 규칙 파일로 읽는 환경(host.json의 always-on)에서는 상시 글 대신 설정으로 바뀐 대목만 넣는다.
prompt-submit  매 턴 한 줄을 넣는다. 기본값이면 "답은 한국어 존댓말로 쓴다."다.
               language가 follow면 사용자가 방금 쓴 글의 글자를 세어(코드, 경로, 이름은 빼고) 한국어, 영어, 그 밖의 한 줄 가운데 고른다.
               사용자의 글이 다른 언어의 답을 직접 청하면("영어로", "in English") 세션 상태 폴더에 표시를 남기고, 아니면 지난 표시를 지운다.
stop           마지막 답에서 코드, 링크 주소, 경로를 뺀 글자가 20자 이상인데 한글이 그 30%에 못 미치면 다시 쓰게 한다.
               영어 문장에 한국어 낱말 몇 개가 섞인 답도 걸린다.
               그렇게 다시 쓴 답은 통과시켜서 끝없이 돌지 않게 한다.
               그 턴에 사용자가 다른 언어의 답을 청했다는 표시가 있으면 지우고 막지 않는다. 표시를 놓친 턴은 예전처럼 한 번 막는다.
question-card  질문 카드의 질문과 선택지에 한글이 없으면 막는다. 선택지는 글 하나이거나 제목과 설명의 묶음이다.

설정(하네스 집의 harness.json)의 language, tone, confirm이 기본값이 아니면 옆의 choices.md를 읽어 상시 글의 대목을 바꾸고
매 턴 한 줄을 고른다. language가 ko가 아니면 끝 검사와 질문 카드 검사는 아무것도 하지 않는다. 설정을 읽는 일은 옆의 home.py가 한다.

입력의 필드 이름, 글을 넣는 모양, 막는 방법은 환경마다 다르다. 그 약속은 옆의 host.py가 꾸러미의 host.json에서 읽는다.
환경이 늘어도 이 파일은 그대로다.
훅이 고장 나도 사용자의 작업은 막지 않는다. 오류는 모두 통과(0)다. 대신 제 일을 못 했다는 것을 사용자에게 세션에 한 번 알린다
(host.py의 notice). 세션을 시작할 때는 다른 모드가 쓸 파일(choices.md, 상시 글, home.py)과 설정까지 미리 읽어 보고 알린다.
이 파일은 파이썬 3.7의 문법으로 읽혀야 한다. 낮은 파이썬에서도 host.py가 알림을 낼 수 있게 하려는 것이다.
"""
import itertools
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # 꾸러미 폴더에 __pycache__를 남기지 않는다
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
HANGUL = re.compile(r"[가-힣ㄱ-ㅎㅏ-ㅣ]")
LATIN = re.compile(r"[A-Za-z]")
FENCE = re.compile(r"```.*?```", re.S)
# 인라인 코드·링크 주소와 / 또는 \ 가 든 낱말(URL 포함)을 뺀다.
# 경로가 아니면 다음 코드·링크 전까지 한꺼번에 넘겨, 긴 낱말의 매 글자에서 경로를 다시 찾지 않는다.
MARKUP = r"`[^`\n]*`|\]\([^)\s]*\)"
PARTS = re.compile(rf"{MARKUP}|\S*[/\\]\S*|((?:(?!{MARKUP})\S)+)")
KOREAN_SHARE = 0.3  # 한글 / (한글 + 라틴 글자)가 이보다 낮으면 막는다. 한국어 답 203개는 모두 0.82 이상, 영어 답 둘은 0.02 이하였다
TURN_LINE = "답은 한국어 존댓말로 쓴다."  # 기본값의 매 턴 한 줄. choices.md의 language=ko tone=polite 절과 같다
SECTION = re.compile(r"^## (.+)$", re.M)  # choices.md의 절 제목. 열쇠=값을 공백으로 잇는다
PIECE = re.compile(r"^(상시 글|매 턴(?:\([^)\n]+\))?):\n\n~~~~text\n(.*?)\n~~~~$", re.M | re.S)  # 절 안의 대목
# 사용자의 글에서 글자를 셀 때 더 빼는 것: 점이나 밑줄로 이은 이름(ledger.py, by_category)
NAMES = re.compile(r"(?<!\S)\S*\w[._]\w\S*")
# 영어로 볼 때 하나라도 있어야 하는 낱말. 다른 라틴 글자 언어에도 흔한 낱말(a, in, is, was, me, to, for 같은 것)은 넣지 않았다.
# 그런 낱말로 가리면 독일어("Was ist das?"), 네덜란드어("Wat is dit?"), 노르웨이어("for noe")를 영어로 본다.
# have와 has도 뺐다. 스페인어("¿Has visto …?")와 덴마크어("en have")에 있다
ENGLISH = frozenset(
    "the this that these those what which why how when where who does did would could should "
    "you your please show tell with and are were there here just about from".split()
)
# 사용자가 이 턴에 다른 언어의 답을 직접 청했다. 그 턴은 끝 검사를 건너뛴다. 놓치면 예전처럼 끝 검사가 한 번 막는다
OTHER_LANGUAGE = re.compile(
    r"(?:영어|영문|일본어|일어|중국어|독일어|프랑스어|스페인어|러시아어|베트남어|English|Japanese|Chinese)\s*(?:으로|로)"
    r"|\bin (?:English|Japanese|Chinese|German|French|Spanish)\b",
    re.I,
)
ASKED = ".asked-other-language"  # 그 표시. 세션 상태 폴더에 <세션 id>.asked-other-language로 둔다
PERSONAL = "# 사용자의 개인 규칙\n\n아래는 사용자가 `{path}`에 적어 둔 개인 규칙이다. 사용자의 지시와 똑같이 따른다."
DUTIES = {  # 모드마다 이 훅이 하는 일. 제 일을 못 했다고 알릴 때 빠진 것으로 적는다
    "session-start": "세션을 시작할 때 넣는 규칙 글",
    "prompt-submit": "매 턴 한 줄",
    "stop": "끝 검사",
    "question-card": "질문 카드 검사",
}
CHANGED = (  # 상시 글을 규칙 파일로 읽는 환경에서, 설정으로 바뀐 대목을 알리는 글
    "# clonamic 하네스 설정\n\n"
    "사용자가 설정을 바꿨다. 공통 규칙에서 아래의 원래 대목은 따르지 않고, 그 자리에 바뀐 대목을 따른다."
)


def sections():
    """choices.md를 [(조건, {"상시 글": 대목, "매 턴": 한 줄})]로 읽는다."""
    parts = SECTION.split((ROOT / "choices.md").read_text(encoding="utf-8"))[1:]
    return [(dict(word.split("=", 1) for word in head.split()), dict(PIECE.findall(body))) for head, body in zip(parts[::2], parts[1::2])]


def chosen_pieces(chosen, defaults):
    """고른 값 → (상시 글에서 바꿀 [(원래 대목, 바뀐 대목)], 매 턴 한 줄). 기본값이면 choices.md를 읽지 않는다."""
    if chosen == defaults:
        return [], {"매 턴": TURN_LINE}
    found = sections()
    base = {frozenset(when): piece for when, piece in found if all(defaults[key] == value for key, value in when.items())}
    swaps, lines = [], {"매 턴": TURN_LINE}
    for when, piece in found:
        if all(chosen[key] == value for key, value in when.items()):
            old = base[frozenset(when)]
            if piece is not old:
                swaps.append((old["상시 글"], piece["상시 글"]))
            if "매 턴" in piece:
                lines = {name: text for name, text in piece.items() if name.startswith("매 턴")}
    return swaps, lines


def always_on(host, swaps):
    """설정대로 바꾼 상시 글. 규칙 파일로 읽는 환경에서는 그 파일이 원본이다."""
    text = (ROOT / (host.facts.get("always-on") or "always-on.md")).read_text(encoding="utf-8")
    for old, new in swaps:
        if text.count(old) != 1:
            raise ValueError("choices.md의 기본값 대목이 상시 글과 다르다")
        text = text.replace(old, new)
    return text


def check(host, home):
    """세션을 시작할 때, 다른 모드가 쓸 파일을 미리 읽어 본다. 설정의 모든 조합으로 상시 글을 조립해 본다."""
    try:
        always_on(host, [])
    except OSError:
        host.missing(host.facts.get("always-on") or "always-on.md", "공통 규칙이 이 세션에 들어가지 않았습니다.")
        return
    try:
        for values in itertools.product(*home.CHOICES.values()):
            always_on(host, chosen_pieces(dict(zip(home.CHOICES, values)), home.DEFAULTS)[0])
    except Exception:
        changed = home.chosen() != home.DEFAULTS
        lost = "설정으로 바꾼 대목 대신 기본값의 규칙이 들어갔습니다." if changed else "지금은 기본값이라 빠진 것이 없지만, 설정을 바꾸면 기본값으로 돕니다."
        host.missing("choices.md", lost)


def session_start(host, home):
    check(host, home)
    try:
        swaps = chosen_pieces(home.chosen(), home.DEFAULTS)[0]
        always_on(host, swaps)
    except Exception:  # choices.md가 깨졌으면 설정을 버리고 기본값의 상시 글이라도 넣는다
        swaps = []
    if host.facts.get("always-on"):  # 상시 글은 규칙 파일로 이미 들어갔다. 바뀐 대목만 알린다
        text = "\n\n".join([CHANGED] + [f"원래 대목:\n\n~~~~text\n{old}\n~~~~\n\n바뀐 대목:\n\n~~~~text\n{new}\n~~~~" for old, new in swaps]) if swaps else ""
    else:
        text = always_on(host, swaps)
    block = home.personal("agent_config.md", PERSONAL, lambda block: host.fits(after(text, block)))
    text = after(text, block) if block else text
    return host.inject(text) if text else host.idle()


def after(text, block):
    """text 뒤에 빈 줄 하나를 두고 block을 붙인다."""
    return f"{text.rstrip(chr(10))}\n\n{block}" if text else block


def turn_line(host, home):
    try:
        lines = chosen_pieces(home.chosen(), home.DEFAULTS)[1]
    except Exception:  # choices.md가 깨졌으면 기본값의 한 줄을 넣는다
        host.missing("choices.md", "설정으로 바꾼 매 턴 한 줄 대신 기본값의 한 줄이 들어갔습니다.")
        return TURN_LINE
    if len(lines) == 1:
        return lines["매 턴"]
    script = written_in(host.read("prompt") or "")
    return lines["매 턴"] if script == "한국어" else lines.get(f"매 턴({script})", lines["매 턴"])


def prose_only(text, gap=""):
    return PARTS.sub(lambda part: part[1] or gap, FENCE.sub(gap, text))


def written_in(prompt):
    """사용자가 방금 쓴 글의 언어: "한국어", "영어", "그 밖". 코드, 경로, 이름은 빼고 글자를 센다."""
    text = NAMES.sub(" ", prose_only(prompt, " "))
    hangul, latin = len(HANGUL.findall(text)), len(LATIN.findall(text))
    other = sum(char.isalpha() for char in text) - hangul - latin
    if other > hangul + latin:
        return "그 밖"
    if hangul and hangul >= KOREAN_SHARE * (hangul + latin):
        return "한국어"
    if latin >= 4 and ENGLISH & set(re.findall(r"[a-z]+", text.lower())):  # "ok" 같은 짧은 글은 가리지 않는다
        return "영어"
    return "그 밖"


def asked_mark(host):
    """이 세션의 표시 파일. 세션 id를 파일 이름으로 쓸 수 없으면 None이다."""
    from host import SESSIONS

    session = host.read("session") or ""
    return SESSIONS / f"{session}{ASKED}" if re.fullmatch(r"[\w-]{1,128}", session) else None


def remember_request(host):
    """사용자의 글이 다른 언어의 답을 청하면 표시를 남기고, 아니면 지난 턴의 표시를 지운다."""
    mark = asked_mark(host)
    if mark is None:
        return
    if OTHER_LANGUAGE.search(prose_only(host.read("prompt") or "")):
        mark.parent.mkdir(parents=True, exist_ok=True)
        mark.touch()
    elif mark.exists():
        mark.unlink()


def asked_other(host):
    """이 턴에 다른 언어의 답을 청했는가. 표시가 있으면 지우고 참을 돌려준다."""
    mark = asked_mark(host)
    if mark is None or not mark.exists():
        return False
    mark.unlink()
    return True


def stop(host):
    if host.read("already-blocked") or not korean() or asked_other(host):
        return host.idle()
    prose = prose_only(host.read("last-answer") or "")
    hangul, latin = len(HANGUL.findall(prose)), len(LATIN.findall(prose))
    if hangul + latin >= 20 and hangul < KOREAN_SHARE * (hangul + latin):
        return host.block("마지막 답이 한국어가 아니다. 같은 내용을 한국어로 다시 써라.")
    return host.idle()


def question_card(host):
    if not korean():
        return host.idle()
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


def korean():
    """답을 한국어로 고정한 설정인가. 끝 검사와 질문 카드 검사는 그때만 돈다."""
    import home

    return home.chosen()["language"] == "ko"


def run(host):
    if not host.active():
        return host.idle()
    try:
        import home
    except Exception:
        host.missing("hooks/home.py", "설정과 개인 규칙을 읽지 못해 이번 훅의 일이 빠졌습니다.")
        return host.idle()
    for problem in home.problems():
        host.warn(problem)
    if host.mode == "session-start":
        return session_start(host, home)
    if host.mode == "prompt-submit":
        try:
            remember_request(host)
        except Exception:
            host.missing("hooks/hook.py", "다른 언어로 청한 턴을 알아보지 못해 끝 검사가 그 답을 한 번 막을 수 있습니다.")
        return host.inject(turn_line(host, home))
    if host.mode == "stop":
        return stop(host)
    if host.mode == "question-card":
        return question_card(host)
    return 0


if __name__ == "__main__":
    try:
        sys.path.insert(0, str(HERE))  # 훅 명령의 -I는 이 폴더를 모듈 찾는 길에 넣지 않는다
        from host import main
    except Exception:  # host.py가 없거나 깨졌다. 알릴 길이 없어서 조용히 통과한다
        sys.exit(0)
    sys.exit(main(run, DUTIES) or 0)
