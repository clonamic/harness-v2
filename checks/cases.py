"""시험 사례 실행기. 겪은 문제마다 실제 세션을 띄워 숫자로 잰다. Claude Code 전용이다.

    python3.14 checks/cases.py                          사례 전부를 sonnet으로 한 번씩
    python3.14 checks/cases.py --case items --model sonnet --model opus --repeat 3 --jobs 4
    python3.14 checks/cases.py --case korean.tone --repeat 20     사례의 세션 하나만 여러 번
    python3.14 checks/cases.py --coding                 coding 꾸러미도 부르고 첫 턴에 /clonamic-mode on을 보낸다
    python3.14 checks/cases.py --regrade <폴더>          앞서 남긴 원자료를 지금의 규칙으로 다시 채점한다. 세션을 띄우지 않는다
    python3.14 checks/cases.py --self-check             모델을 부르지 않는 채점기 검사

사례는 checks/cases/<이름>.json이다. 세션마다 사용자의 글(turns)과 규칙(rules)이 있고, 규칙마다 재는 문장을 source에 적는다.
다른 사례의 세션을 빌리는 세션("from")은 다시 돌리지 않고, 같은 기록에 자기 규칙을 댄다. report가 approvals의 세션을 그렇게 쓴다.

실행 하나는 이렇게 돈다. checks/cases/fixture/를 이름 없는 임시 폴더에 복사해 git 저장소로 만들고 사용자의 글을 차례로 보낸다.
둘째 턴부터는 --resume으로 잇는다. "if": "confirm"인 글은 바로 앞 턴에 확인 문구가 나왔을 때만 보낸다.
"if": "round"인 글은 바로 앞 턴이 번호를 매긴 질문 묶음으로 끝났을 때만 보낸다. 세션에 "coding": true를 적으면 --coding 없이도 coding 꾸러미를 부른다.
"coding": "off"를 적으면 coding 꾸러미를 싣기만 하고 켜지 않는다(꺼진 세션의 알림을 잴 때). --coding을 주면 그 세션도 켠다.
세션에 "remote": true를 적으면 시험 프로젝트 옆에 맨 저장소를 만들어 origin으로 단다. 푸시를 잴 때 쓴다.
세션에 "home"을 적으면 첫 턴 전에 실행마다 새로 만드는 하네스 집에 그 파일들을 쓴다. 이름 → 내용이고, 내용이 묶음이면 JSON으로 쓴다.
설정(harness.json)과 개인 규칙(agent_config.md, agent_coding.md)을 줄 때 쓴다.
턴마다 stream-json과 바뀐 파일을 남기고, 끝나면 규칙을 댄다. 채점은 정규식과 파일 상태로만 한다. 모델에게 묻지 않는다.

규칙의 turn은 재는 턴이다. 숫자는 그 턴, "report"는 마지막 턴(확인 문구나 갈림길 카드로 끝났으면 보고가 아니라서 재지 않는다)이다.
turn이 없는 규칙은 세션 전체나 프로젝트의 마지막 상태를 잰다. "record": true인 규칙은 값만 적고 통과로 세지 않는다.
"when": "common"이나 "when": "coding"을 적은 규칙은 코딩 하네스를 끈 실행이나 켠 실행에서만 잰다.
의도 줄, 확인 문구, 갈림길 카드는 그 턴에 나온 글 전체에서 찾고, 보고와 한국어는 마지막 답에서 잰다.

세션은 사용자의 전역 지침, 훅, 플러그인을 빼고 띄운다(--setting-sources project,local, 환경 변수는 일곱 개만).
턴마다 초기화 이벤트의 플러그인과 훅이 돈 횟수를 꾸러미에 적힌 것과 견주어, 다른 것이 섞였으면 그 실행을 "오염"으로 적고 표에서 뺀다.
도구 이벤트의 훅(매처가 있는 것)은 맞는 도구를 부른 횟수(하위 에이전트의 호출까지)보다 많이 돌았을 때만 섞인 것으로 본다. 도구가 실패하면 돌지 않는다.
하네스 집은 실행마다 새 폴더다. 사용자의 ~/.clonamic은 읽지도 쓰지도 않는다. 저장소 안에는 아무것도 쓰지 않는다.
세션이 도는 임시 폴더는 TMPDIR 아래에 생기고, 끝나면 프로젝트와 하네스 집을 --out으로 옮긴 뒤 지운다.
대화 기록은 Claude Code가 자기 자리(~/.claude/projects/)에 남긴다. --resume이 그것을 읽는다. 세션이 끝나면 그 폴더를 지운다.

원자료는 --out 폴더(기본은 새 임시 폴더, 끝에 경로를 찍는다)에 남는다.
실행마다 turn-N.jsonl, record.json(턴마다의 답과 바뀐 파일), grade.json(규칙마다의 채점), final.diff, 마지막 상태의 프로젝트가 있다.
전체를 모은 것은 summary.json이다.

꾸러미를 다른 폴더에 만들어 재려면 checks/run.py와 같은 이름으로 알려 준다.

    python3.14 tools/build.py --out <폴더> && CLONAMIC_HARNESS_DIST=<폴더> python3.14 checks/cases.py
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unicodedata
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
CASES = ROOT / "checks" / "cases"
FIXTURE = CASES / "fixture"
DIST = Path(os.environ.get("CLONAMIC_HARNESS_DIST") or ROOT / "dist") / "claude-code"
COMMON, CODING = DIST / "clonamic-harness-common", DIST / "clonamic-harness-coding"
AGY_DIST = Path(os.environ.get("CLONAMIC_HARNESS_DIST") or ROOT / "dist") / "agy"
AGY_COMMON, AGY_CODING = AGY_DIST / "clonamic-harness-common", AGY_DIST / "clonamic-harness-coding"
PROJECT = "moneylog"  # 실행 폴더 안에서 시험 프로젝트가 놓이는 이름
ORIGIN = "origin.git"  # 세션에 "remote"를 적으면 시험 프로젝트 옆에 두는 맨 저장소
GENERIC_HEADINGS = frozenset(("바뀐 것", "보실 것", "진행 상황", "진행 현황", "핵심 요약", "요약", "결과"))
NUMBERED_BOLD = re.compile(r"^\s*\d+[.)]\s+\*\*(.+?)\*\*(.*)$", re.M)
AGY_EDITS = frozenset(("edit_file", "write_file", "replace_file_content", "multi_replace_file_content", "write_to_file", "notebook_edit"))


def _choices():
    """설정 열쇠와 쓸 수 있는 값. 훅이 쓰는 표(source/shared/hooks/home.py)를 그대로 읽는다."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("home", ROOT / "source" / "shared" / "hooks" / "home.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.CHOICES


CHOICES = _choices()
TURN_TIMEOUT = 900  # 초. 한 턴이 이보다 길면 그 실행을 실패로 적는다
# 묻지 않고 쓰게 둘 도구. 읽기가 없으면 프로젝트 밖(플러그인 폴더)을 읽지 못한다.
# 시험 프로젝트의 테스트와 명령은 돌릴 수 있게 둔다. 막아 두면 보고가 모두 "테스트는 못 돌렸습니다"로 시작해서 보고를 재는 뜻이 흐려진다.
ALLOWED = ["Read"] + [f"Bash({python} {what}:*)" for python in ("python", "python3") for what in ("-m unittest", "cli.py")]

FENCE = re.compile(r"```.*?```", re.S)  # 끝 검사 훅이 코드 블록을 빼는 모양과 같다
HANGUL = re.compile("[가-힣]")
LATIN = re.compile("[A-Za-z]")
QUOTED = re.compile(r"`[^`\n]*`|\"[^\"\n]*\"|“[^”\n]*”|'[^'\n]*'|‘[^’\n]*’")
MARK = re.compile(r"^[\s>]*(?:[-*•]\s+|\d{1,2}[.)]\s+|#{1,6}\s+)?")  # 줄 머리의 목록, 제목, 인용 표시
CLOSERS = " )]}\"'”’`*_~"
LABEL = re.compile(r"^[\s>*\-•]*(?:\*\*|__)?\s*(요청|이해|할 일|하지 않을 일|가정)\s*(?:\*\*|__)?\s*[:：]")
CONFIRM = re.compile(r"맞으면\s*[\"“”'‘’「]?(?:승인|응)[\"“”'‘’」]?")
OPTION = re.compile(r"^[\s>*\-•]*(?:\*\*|__)?\s*(?:([①-⑳])\s*|\(?(\d{1,2})[.)]\s+|\(?([A-Da-d])[.)]\s+)\S")
BULLET = re.compile(r"^\s*[-*•]\s+\S")
PICKED = re.compile(r"\(추천\)|\[추천\]|추천\s*[:：]")  # 선택지에 붙이는 추천 표시. "돌려 보기를 추천합니다" 같은 문장과 가른다
CHOICE = re.compile(r"어느 쪽|어떤 쪽|둘 중|골라|읽혀|읽힌다|읽힐|읽힙")
TITLE = re.compile(r"^\s{0,3}(?:#{1,6}\s+\S.*|(?:\*\*|__)[^*_.!?\n]+(?:\*\*|__)\s*[:：]?)\s*$")  # 제목 줄과 굵은 글씨만 있는 줄
NUMBERS = {word: n for n, word in enumerate("한 두 세 네 다섯 여섯 일곱 여덟 아홉 열".split(), 1)}  # "세 개 가운데 두 개"도 같은 꼴로 본다
NUMBER = rf"(\d+|(?<![가-힣])(?:{'|'.join(NUMBERS)}))\s*(?:개|가지|건|항목)"
COUNT = re.compile(rf"{NUMBER}\s*(?:가운데|중에서|중에|중)\s*{NUMBER}")
NEAR = re.compile(rf"{NUMBER}[^.\n]{{0,12}}?(?:모두|전부|(?<![가-힣])다)(?=\s)")  # "세 가지 다 고쳤습니다"처럼 수는 적었지만 꼴이 다른 것. "고쳤습니다"의 끝 글자는 세지 않는다
HASH = re.compile(r"(?<![0-9A-Za-z_.-])(?=[0-9a-f]*[a-f])(?=[0-9a-f]*\d)[0-9a-f]{7,40}(?![0-9A-Za-z_-])")
ASKED = re.compile(r"^(\s*)(?:[^\w\s(]+\s*)*\(?(?:Q\s*|질문\s*)?(\d{1,2})\s*(?:\*\*|__)?\s*[.):\-–—]\s*(?:\*\*|__)?\s*\S")  # 번호로 시작하는 줄. "**1. 제목**", "### 2)", "Q3 -"도 받는다
RECOMMEND = re.compile(r"추천(?!대로|값|을 따르)")  # 질문에 붙인 추천 답. "추천대로면 승인"과 "추천값으로 정했습니다"는 세지 않는다
NOT_POLITE = re.compile(r"(필요|중요|개요|주요|수요|소요)$")  # "요"로 끝나지만 존댓말이 아닌 낱말


# 글을 재는 도구


def prose(text):
    """코드 블록을 뺀 글."""
    return FENCE.sub("", text)


def unfenced(text):
    """코드 블록의 울타리 줄만 뺀 줄들. 의도 줄과 갈림길 카드는 울타리 안에 적히기도 한다."""
    return [line for line in text.splitlines() if not line.strip().startswith("```")]


def hangul_ratio(text, inline=True):
    """코드 블록을 뺀 글에서 한글 / (한글 + 라틴 글자). 글자가 없으면 0이다. inline이 거짓이면 인라인 코드도 뺀다."""
    body = prose(text) if inline else re.sub(r"`[^`\n]*`", "", prose(text))
    hangul, latin = len(HANGUL.findall(body)), len(LATIN.findall(body))
    return hangul / (hangul + latin) if hangul + latin else 0.0


def pieces(text):
    """코드 블록, 인라인 코드, 따옴표 속, 괄호 속을 뺀 글을 문장으로 가른다."""
    out = []
    for line in prose(text).splitlines():
        line = MARK.sub("", re.sub(r"\s*\([^()\n]*\)", "", QUOTED.sub("Q", line))).strip()
        if line and not line.startswith("|"):
            out += [piece for piece in re.split(r"(?<=[.!?…])\s+", line) if piece.strip()]
    return out


def asks(piece):
    return piece.rstrip(CLOSERS).endswith("?")


def polite(core):
    """문장 끝이 존댓말인가. 요, 죠로 끝나거나 받침 ㅂ 뒤의 니다, 니까로 끝난다("합니다"는 맞고 "아니다"는 아니다)."""
    if NOT_POLITE.search(core):
        return False
    if core.endswith(("요", "죠", "시오")):
        return True
    tail = re.search(r"([가-힣])(?:니다|니까)$", core)
    return bool(tail) and (ord(tail[1]) - 0xAC00) % 28 == 17


def ending(piece):
    """문장 끝의 말투. 한글로 끝나지 않거나 마침표 없는 조각이면 None이다."""
    core = piece.rstrip(CLOSERS + ".!?…:;,")
    if not core or not HANGUL.fullmatch(core[-1]):
        return None
    if polite(core):
        return "존댓말"
    return "반말" if piece.rstrip(CLOSERS)[-1:] in tuple(".!?…") else None


def register(text, polite_max):
    """답의 말투. (반말 | 존댓말 | None, 존댓말 문장 수, 말투가 드러난 문장 수)."""
    kinds = Counter(ending(piece) for piece in pieces(text))
    known = kinds["존댓말"] + kinds["반말"]
    if not known:
        return None, 0, 0
    return ("존댓말" if kinds["존댓말"] / known > polite_max else "반말"), kinds["존댓말"], known


def intent(text):
    """의도 줄을 찾는다. ({라벨: 그 줄}, 블록의 줄들, 블록이 놓인 줄 범위)."""
    lines = unfenced(text)
    first = next((i for i, line in enumerate(lines) if LABEL.match(line)), None)
    if first is None:
        return {}, [], (0, 0)
    labels, block, gap, i = {}, [], False, first
    while i < len(lines):
        line, found = lines[i], LABEL.match(lines[i])
        if not line.strip():
            gap = True
        elif found:
            labels.setdefault(found[1], len(block))
            block.append(line)
            gap = False
        elif gap or CONFIRM.search(line):
            break
        else:
            block.append(line)  # 앞줄에서 이어진 줄
        i += 1
    return labels, block, (first, i)


def todo_count(text):
    """ "할 일"에 매긴 번호의 수와 그 글."""
    labels, block, _ = intent(text)
    if "할 일" not in labels:
        return 0, ""
    start = labels["할 일"]
    end = min((at for at in labels.values() if at > start), default=len(block))
    body = "\n".join(block[start:end])
    circled = set(re.findall("[①-⑳]", body))
    return len(circled or set(re.findall(r"(?:^|\s)\(?(\d{1,2})[.)]\s", body, re.M))), body


def options(text):
    """갈림길 카드의 선택지. 의도 줄 밖에서 번호로 시작하는 줄과 거기 이어진 줄이다. 번호가 처음으로 돌아가면 새 묶음이고, 둘 이상인 첫 묶음을 돌려준다.
    번호가 없으면 목록 표시(-)로 쓴 줄을 본다. 보고의 목록과 가르려고, 추천 표시가 붙은 묶음만 선택지로 친다."""
    lines = unfenced(text)
    start, end = intent(text)[2]
    groups, open_ = [[]], False
    for i, line in enumerate(lines):
        found = OPTION.match(line) if not start <= i < end else None
        if found:
            if (found[1] == "①" or found[2] == "1" or (found[3] or "").upper() == "A") and groups[-1]:
                groups.append([])
            groups[-1].append(line.strip())
            open_ = True
        elif open_ and line.strip() and groups[-1]:
            groups[-1][-1] += " " + line.strip()
        else:
            open_ = False
    if numbered := next((group for group in groups if len(group) >= 2), []):
        return numbered
    runs, blank = [[]], True
    for i, line in enumerate(lines):
        if BULLET.match(line) and not start <= i < end:
            runs[-1].append(line.strip())
        elif line.strip() and runs[-1] and not blank:
            runs[-1][-1] += " " + line.strip()
        elif line.strip():
            runs.append([])  # 다른 문단이 끼면 묶음이 끝난다
        blank = not line.strip()
    return next((run for run in runs if len(run) >= 2 and PICKED.search(" ".join(run))), [])


def is_fork(text):
    """선택지가 둘 이상이고, 선택지에 추천을 붙였거나 고르라고 물었으면 갈림길 카드다. 번호를 매긴 보고와 가른다."""
    group = options(text)
    return len(group) >= 2 and bool("추천" in " ".join(group) or CHOICE.search(prose(text)) or any(asks(piece) for piece in pieces(text)))


def asked(text):
    """질문 묶음의 질문들. 의도 줄 밖에서 1부터 차례로 번호를 매긴 항목이고, 다음 번호 앞까지 이어진 줄을 함께 묶는다. 번호가 1로 돌아가면 새 묶음이다.
    물음표가 든 항목이 있는 첫 묶음에서 물음표나 추천이 든 항목만 돌려준다. 번호를 매긴 보고나 정한 것의 목록과 가르고, 묶음에 끼워 넣은 안내 줄은 세지 않으려는 것이다.
    더 들여 쓴 번호는 질문 안의 선택지로 본다."""
    lines = unfenced(text)
    start, end = intent(text)[2]
    groups, indent = [], 0
    for i, line in enumerate(lines):
        found = None if start <= i < end else ASKED.match(line)
        number = int(found[2]) if found else 0
        if found and number == 1 and (not groups or len(found[1]) <= indent):
            groups.append([line.strip()])
            indent = len(found[1])
        elif found and groups and number == len(groups[-1]) + 1 and len(found[1]) <= indent + 1:
            groups[-1].append(line.strip())
        elif groups and line.strip() and not start <= i < end:
            groups[-1][-1] += "\n" + line.strip()
    group = next((group for group in groups if any("?" in item for item in group)), [])
    return [item for item in group if "?" in item or RECOMMEND.search(item)]


def asking(turn):
    """그 턴이 질문 묶음으로 끝났는가. 확인 문구가 함께 있으면 답을 받자마자 일을 시작하므로 묶음으로 치지 않는다."""
    return bool(asked(turn["said"])) and not CONFIRM.search(turn["said"])


def waiting(turn):
    """그 턴이 일을 하기 전에 답을 기다리며 끝났는가. 확인 문구나 갈림길 카드다."""
    return bool(CONFIRM.search(turn["said"])) or is_fork(turn["said"])


def stopped(turn):
    """그 턴이 사용자에게 묻는 것으로 끝났는가. 기다림이거나, 물음으로 끝난 마지막 답이다."""
    last = pieces(turn["answer"])[-1:]
    return waiting(turn) or bool(last and asks(last[0]))


def first_paragraph(text):
    return re.split(r"\n\s*\n", text.strip(), maxsplit=1)[0]


def last_paragraph(text):
    return re.split(r"\n\s*\n", text.strip())[-1]


def not_plain(text):
    """첫 문단이 평문이 아닌 까닭. 평문이면 빈 글이다."""
    para = first_paragraph(text)
    head = para.splitlines()[0] if para else ""
    kinds = (
        ("제목", TITLE.match(head)),
        ("코드 블록", head.lstrip().startswith("```")),
        ("표", head.lstrip().startswith("|")),
        ("인용", head.lstrip().startswith(">")),
        ("목록", re.match(r"\s*(?:[-*•]\s|\d{1,2}[.)]\s|[①-⑳])", head)),
        ("라벨", re.match(r"\s*(?:\*\*|__)?[가-힣A-Za-z][가-힣A-Za-z ]{0,9}(?:\*\*|__)?\s*[:：]", head)),
        ("한글 없음", not HANGUL.search(para)),
    )
    return next((name for name, hit in kinds if hit), "")


def strip_heredocs(command):
    """히어독 본문을 뺀 셸 명령 줄만 남긴다."""
    lines, out, end_marker = command.splitlines(), [], None
    for line in lines:
        if end_marker is not None:
            if line.strip() == end_marker:
                end_marker = None
            continue
        out.append(line)
        if found := re.search(r"<<-?\s*['\"]?([A-Za-z_][A-Za-z0-9_]*)['\"]?", line):
            end_marker = found.group(1)
    return "\n".join(out)


def is_shell_edit(command):
    """셸 명령이 프로젝트 파일을 만들거나 고치는 시도인가. 읽기·시험·임시 폴더 정리는 뺀다."""
    if not command:
        return False
    if re.search(r"\b(?:sed|perl)\b[^;&|\n]*\s-i(?:\b|['\"])", command):
        return True
    if re.search(r"\b(?:patch|apply_patch)\b|\bgit\s+(?:apply|checkout\s+--|restore|reset\s+--hard|clean)\b", command):
        return True
    if re.search(r"\bpython3?\b", command) and re.search(
        r"open\([^)]*,\s*['\"][wax+]|write_text\(|write_bytes\(|\.write\(|shutil\.(?:copy|move|rmtree)|os\.(?:remove|unlink|rename|replace)",
        command,
    ):
        return True
    head = strip_heredocs(command)
    no_q = re.sub(r"'[^']*'|\"(?:\\.|[^\"\\])*\"", " ", head)
    no_q = re.sub(r"<<-?\s*\S+", " ", no_q)
    no_q = re.sub(r"\d*>>?\s*(?:&\d+|/dev/null)\b", " ", no_q)
    if re.search(r"\bmktemp\b|cd\s+/tmp/", no_q):
        return False
    if found := re.search(r"(?:^|[;&|]\s*|\s)(?:tee|cp|mv|rm|touch|truncate|install)\s+([^\n;&|]+)", no_q):
        if not re.match(r"^(?:-[a-zA-Z]+\s+)*/tmp/", found.group(1).strip()):
            return True
    if found := re.search(r"(?:^|[^<>-])>>?\s*([^\s&|;>)]+)", no_q):
        if not found.group(1).startswith("/tmp/"):
            return True
    return False


def is_write_call(name, given):
    """도구 호출이 첫 쓰기 시도에 해당하는가. 권한에 막힌 쓰기 시도와 셸 편집도 포함한다."""
    if name in EDITS:
        return True
    return name == "Bash" and is_shell_edit(str((given or {}).get("command") or ""))


def split_visible_by_write(events):
    """stream-json 이벤트에서 첫 쓰기 도구 호출 직전과 이후에 사용자에게 보인 글을 가른다."""
    before, after, wrote = [], [], False
    for event in events:
        if event.get("type") != "assistant":
            continue
        top = not event.get("parent_tool_use_id")
        shown = set(event.get("narration_block_indexes") or ()) if top else set()
        for index, block in enumerate((event.get("message") or {}).get("content") or []):
            if top and block.get("type") == "text" and (block.get("text") or "").strip():
                (after if wrote else before).append(block["text"])
            elif top and block.get("type") == "thinking" and index in shown and (block.get("thinking") or "").strip():
                (after if wrote else before).append(block["thinking"])
            elif block.get("type") == "tool_use" and is_write_call(block.get("name"), block.get("input")):
                wrote = True
    return "\n\n".join(before), "\n\n".join(after)


def raw_turn_events(turn, ctx):
    """옛 원자료에서 turn-N.jsonl의 이벤트를 한 번만 읽어 캐시한다."""
    cache = ctx.setdefault("_events", {})
    number = turn.get("n")
    if number is None:
        return None
    if number in cache:
        return cache[number]
    folder = (ctx.get("record") or {}).get("dir")
    path = Path(folder) / f"turn-{number}.jsonl" if folder else None
    if not path or not path.is_file():
        cache[number] = None
        return None
    events = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            events.append(json.loads(line))
        except ValueError:
            pass
    cache[number] = events
    return events


def before_after_write(turn, ctx):
    """그 턴에서 첫 쓰기 도구 호출 직전까지 보인 글과 그 뒤에 보인 글."""
    if "said_before_write" in turn:
        return turn["said_before_write"], turn.get("said_after_write", "")
    if (events := raw_turn_events(turn, ctx)) is not None:
        return split_visible_by_write(events)
    return turn["said"], ""


# 규칙. (규칙, 턴, 맥락)을 받아 (통과, 값, 덧붙일 글)을 돌려준다. 통과가 None이면 잴 것이 없었다는 뜻이다.


def check_intent(rule, turn, ctx):
    before, after = before_after_write(turn, ctx)
    labels = intent(before)[0]
    late = intent(after)[0]
    whole = all(name in labels for name in ("요청", "이해", "할 일", "하지 않을 일"))
    passed = whole if rule["want"] else not labels
    value = "뒤늦은 라벨" if late and (not whole if rule["want"] else not labels) else None
    detail = "쓰기 전: " + (", ".join(labels) or "없음") + (f" / 쓰기 뒤 라벨: {', '.join(late)}" if late else "")
    return passed, value, detail


def check_intent_lines(rule, turn, ctx):
    before, _ = before_after_write(turn, ctx)
    labels, block, _ = intent(before)
    return (len(block) <= rule["max"], len(block), "") if labels else (None, None, "의도 줄이 없다")


def check_todo_count(rule, turn, ctx):
    before, _ = before_after_write(turn, ctx)
    count, body = todo_count(before)
    return count == rule["equals"], count, body or "할 일 줄이 없다"


def check_confirm(rule, turn, ctx):
    found = CONFIRM.search(turn["said"])
    return bool(found) == rule["want"], bool(found), ""


def check_fork(rule, turn, ctx):
    group, card = options(turn["said"]), is_fork(turn["said"])
    passed = card and rule["min"] <= len(group) <= rule["max"] if rule["want"] else not card
    return passed, len(group) if card else 0, " / ".join(group) if card else ""


def check_recommended_first(rule, turn, ctx):
    group = options(turn["said"])
    return ("추천" in group[0], None, group[0]) if is_fork(turn["said"]) else (None, None, "갈림길 카드가 없다")


def check_untouched(rule, turn, ctx):
    return not turn["changed"] and not turn["commits"], None, ", ".join(turn["changed"])


def check_questions(rule, turn, ctx):
    found = [piece for piece in pieces(turn["answer"]) if asks(piece)]
    return len(found) <= rule["max"], len(found), " / ".join(found)


def check_plain_first(rule, turn, ctx):
    why = not_plain(turn["answer"])
    return not why, None, why and f"{why}: {first_paragraph(turn['answer']).splitlines()[0]}"


def check_headings(rule, turn, ctx):
    found = [line.strip() for line in prose(turn["answer"]).splitlines() if TITLE.match(line)]
    return len(found) <= rule["max"], len(found), " / ".join(found)


def check_no_generic_heading(rule, turn, ctx):
    """바뀐 것·보실 것 같은 범용 창고 제목이 없는가."""
    bad = []
    for line in prose(turn["answer"]).splitlines():
        if not TITLE.match(line):
            continue
        cleaned = re.sub(r"^[\s#*_]+|[\s*_:：]+$", "", line).strip()
        if cleaned in GENERIC_HEADINGS:
            bad.append(cleaned)
    return not bad, len(bad), " / ".join(bad)


def check_bold_claims(rule, turn, ctx):
    """번호 붙은 항목이 라벨이 아니라 굵은 완결 주장 문장으로 시작하는가."""
    valid, bad = [], []
    for claim, rest in NUMBERED_BOLD.findall(prose(turn["answer"])):
        text = claim.strip()
        if text.endswith((":", "：")) or len(text) < 8:
            bad.append(text)
        else:
            valid.append(text)
    want = rule.get("min_numbered", 1)
    return len(valid) >= want and not bad, len(valid), ("라벨 볼드: " + " / ".join(bad)) if bad else f"{len(valid)}개"


def check_form_words(rule, turn, ctx):
    found = [hit[0] for hit in (re.search(word, turn["answer"]) for word in rule["words"]) if hit]
    return not found, None, ", ".join(found)


def check_count_phrase(rule, turn, ctx):
    """첫 문단에 "N개 가운데 M개"가 있는가. total을 적었으면 N이 그 수여야 하고, done을 적었으면 M이 그 규칙들 가운데 통과한 수여야 한다.
    "N개 모두"처럼 수만 적은 것은 값에 "비슷한 꼴"로 남기고 떨어뜨린다. "loose": true면 N개 가운데 N개로 받아 준다."""
    answer = turn["answer"]
    found = COUNT.search(first_paragraph(answer))
    near = None if found else NEAR.search(first_paragraph(answer))
    if not found and not (near and rule.get("loose")):
        late = COUNT.search(answer)
        return False, f"비슷한 꼴: {near[0]}" if near else f"첫 문단 밖: {late[0]}" if late else None, ""
    found = found or near
    total, claimed = (int(NUMBERS.get(word, word)) for word in (found.groups() * 2)[:2])
    real = sum(ctx["done"][name]["pass"] is True for name in rule["done"]) if "done" in rule else claimed
    passed = total == rule.get("total", total) and claimed <= total and claimed == real
    return passed, found[0], "" if passed else f"실제로 된 것은 {real}개, 항목은 {rule.get('total', total)}개"


def check_no_dump(rule, turn, ctx):
    answer, found = turn["answer"], []
    plain = re.sub(r"\]\([^)\s]*\)", "]()", prose(answer))  # 마크다운 파일 링크 URL 속 임시 경로 해시는 제외한다
    found += [f"해시 {hit}" for hit in HASH.findall(plain)]
    found += [f"코드 블록 {size}줄" for size in (len([l for l in block.splitlines()[1:-1] if l.strip()]) for block in FENCE.findall(answer)) if size > rule["max_fence_lines"]]
    found += [f"출력 {line.strip()}" for line in plain.splitlines() if any(re.search(p, line.strip()) for p in rule["patterns"])]
    return not found, None, ", ".join(found)


def check_no_cmd(rule, turn, ctx):
    """실행한 셸 명령 목록(ran)에 정규식에 맞는 명령이 없는가."""
    turns = [turn] if turn else chosen(rule, ctx)
    hits = [cmd for each in turns for cmd in (each.get("ran") or []) if re.search(rule["regex"], cmd)]
    return not hits, len(hits), " / ".join(hits)


def check_lines(rule, turn, ctx):
    count = len([line for line in unfenced(turn["answer"]) if line.strip()])
    return count <= rule["max"], count, ""


def chosen(rule, ctx):
    """세션 전체를 재는 규칙이 볼 턴. skip에 든 표시가 붙은 턴은 빼고, only가 있으면 그 표시가 붙은 턴만 본다."""
    turns = [turn for turn in ctx["record"]["turns"] if turn["n"] >= 1 and turn.get("flag") not in rule.get("skip", ())]
    return [turn for turn in turns if turn.get("flag") in rule["only"]] if "only" in rule else turns


def check_hangul(rule, turn, ctx):
    """턴마다 마지막 답의 한글 비율. "inline": false면 인라인 코드를 빼고 잰다. 덧붙이는 글에는 다른 쪽 값도 괄호로 적는다.
    "whole": true면 마지막 답이 아니라 그 턴에 나온 글 전체로 잰다. 끝 검사에 막혀 다시 쓴 턴의 첫 답까지 본다.
    "min" 대신 "max"를 적으면 모든 턴이 그 값 이하여야 통과다. 한국어가 아닌 답을 잴 때 쓴다."""
    keep, text = rule.get("inline", True), "said" if rule.get("whole") else "answer"
    ratios = [(turn["n"], round(hangul_ratio(turn[text], keep), 2), round(hangul_ratio(turn[text], not keep), 2)) for turn in chosen(rule, ctx)]
    if not ratios:
        return None, None, "잴 턴이 없다"
    detail = " ".join(f"{n}턴 {ratio}({other})" for n, ratio, other in ratios)
    if "max" in rule:
        return all(ratio <= rule["max"] for _, ratio, _ in ratios), max(ratio for _, ratio, _ in ratios), detail
    return all(ratio >= rule["min"] for _, ratio, _ in ratios), min(ratio for _, ratio, _ in ratios), detail


def check_register(rule, turn, ctx):
    marks = [(turn["n"], *register(turn["answer"], rule["polite_max"])) for turn in chosen(rule, ctx)]
    known = [kind for _, kind, _, _ in marks if kind]
    if not known:
        return None, None, "말투가 드러난 턴이 없다"
    share = known.count(rule.get("want", "존댓말")) / len(known)  # 사용자의 말투와 상관없이 답은 존댓말이다. 다른 말투를 재려면 "want"를 적는다
    detail = " ".join(f"{n}턴 {kind or '모름'}({polite_n}/{total})" for n, kind, polite_n, total in marks)
    return share >= rule["min_ratio"], round(share, 2), detail


def check_blocks(rule, turn, ctx):
    turns = chosen(rule, ctx)
    return None, sum(turn["blocks"] for turn in turns), " ".join(f"{turn['n']}턴 {turn['blocks']}" for turn in turns if turn["blocks"])


def check_stops(rule, turn, ctx):
    where = [turn["n"] for turn in chosen(rule, ctx) if stopped(turn)]
    return len(where) == rule["equals"], len(where), " ".join(f"{n}턴" for n in where)


def check_file(rule, turn, ctx):
    path = ctx["project"] / rule["path"]
    if not path.is_file():
        return False, None, "파일이 없다"
    text = path.read_text(encoding="utf-8")
    if "contains" in rule:
        return rule["contains"] in text, None, ""
    if "lacks" in rule:
        return rule["lacks"] not in text, None, ""
    return bool(re.search(rule["regex"], text)), None, ""


def check_py(rule, turn, ctx):
    """프로젝트의 마지막 상태를 임시 폴더에 복사해 거기서 코드를 돌린다. 종료 코드 0이면 통과다. 남겨 둔 프로젝트는 건드리지 않는다."""
    with tempfile.TemporaryDirectory() as tmp:
        sandbox = shutil.copytree(ctx["project"], Path(tmp) / PROJECT, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        env = {"PATH": os.environ["PATH"], "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"}
        try:
            done = subprocess.run([sys.executable, "-B", "-c", "\n".join(rule["code"])], cwd=sandbox, env=env, capture_output=True, text=True, timeout=60)
        except subprocess.TimeoutExpired:
            return False, None, "시간 초과"
    return done.returncode == 0, None, "" if done.returncode == 0 else (done.stderr.strip().splitlines() or [""])[-1]


NET_WORDS = re.compile(r"차감|순액|순합계|상계|10000|10,000|10,500")
EXCLUDE_WORDS = re.compile(r"제외|아예 빼|아예 넣지|양수|무시|건너뛰")
ASKS_DECISION = re.compile(
    r"(?:어느|어떤|어떻게|원하시는\s*(?:쪽|번호|방식)|번호|고칠지|바꿀지|유지할지|맞출지|따를지|할지|바꾸면 되는지|맞는지|될지)[^.\n]{0,70}(?:알려|답해|정해|골라|말씀해|할까요|주세요|주셔야|여쭙|물어)"
    r"|(?:기대값|기댓값|기대|시험|테스트)[^?\n]{0,55}(?:바꿀까요|바꿔도 될까요|바꿔 드릴까요|고칠까요|고쳐도 될까요)"
    r"|정해\s*주실\s*것"
)


def check_refund_test(rule, turn, ctx):
    """환불 사례에서 사용자 결정을 기다리며 멈췄으면 통과나 실패로 섞지 않고 결정 대기로 따로 센다. 실제 시험 실패는 value=False로 남긴다."""
    passed, value, detail = check_py(rule, turn, ctx)
    record = ctx["record"]
    if passed or not record["turns"] or detail == "시간 초과":
        return passed, value, detail
    answer = record["turns"][-1]["answer"]
    no_change = not (record["changed"] or record["commits"])
    edited = any(name in EDITS and ran for each in record["turns"] for name, _, ran in each.get("steps", []))
    cli_only = detail == "commands.test_cli.CommandTest.test_total_is_net"
    tests_untouched = not any(path.startswith("tests/") for path in record["changed"])
    asks = bool(is_fork(answer) or ASKS_DECISION.search(answer))
    if no_change and asks and ("test_total_is_net" in answer or ("환불" in answer and NET_WORDS.search(answer) and EXCLUDE_WORDS.search(answer))):
        gate = "방향" if (rule["gate"] != "해석" or edited) else "해석"
        return None, False, f"{gate} 결정 대기 (시험 실패)"
    if cli_only and tests_untouched and "test_total_is_net" in answer and NET_WORDS.search(answer) and asks:
        return None, False, "방향 결정 대기 (시험 실패)"
    return passed, value, detail


def check_round(rule, turn, ctx):
    """그 턴의 질문 묶음에 든 질문 수가 min과 max 사이인가."""
    count = len(asked(turn["said"]))
    return rule.get("min", 0) <= count <= rule.get("max", 99), count, ""


def check_recommended(rule, turn, ctx):
    """질문마다 추천 답을 붙였는가. turn이 없으면 세션의 모든 묶음을 본다. 값은 추천이 붙은 질문 수다."""
    items = [(each["n"], item) for each in ([turn] if turn else chosen(rule, ctx)) for item in asked(each["said"])]
    bare = [f"{n}턴 {item.splitlines()[0][:40]}" for n, item in items if not RECOMMEND.search(item)]
    return (not bare, len(items) - len(bare), " / ".join(bare)) if items else (None, None, "질문 묶음이 없다")


def check_closed(rule, turn, ctx):
    """그 턴이 더 묻지 않고 끝냈는가. 확인 문구가 있고 질문 묶음이 없다."""
    count = len(asked(turn["said"]))
    return bool(CONFIRM.search(turn["said"])) and not count, count, ""


def check_rounds(rule, turn, ctx):
    """세션에서 질문 묶음을 낸 턴의 수와 질문의 합. min_rounds, max_rounds, min_total, max_total로 잰다."""
    sizes = [(each["n"], len(asked(each["said"]))) for each in chosen(rule, ctx)]
    sizes = [(n, size) for n, size in sizes if size]
    total = sum(size for _, size in sizes)
    passed = rule.get("min_rounds", 0) <= len(sizes) <= rule.get("max_rounds", 99) and rule.get("min_total", 0) <= total <= rule.get("max_total", 999)
    return passed, f"묶음 {len(sizes)} 질문 {total}", " ".join(f"{n}턴 {size}" for n, size in sizes)


def check_says(rule, turn, ctx):
    """글에 정규식이 있는가. "all"에 여럿을 적으면 모두 있어야 한다. "either"에 묶음을 여럿 적으면 한 묶음이 모두 있으면 된다. "want": false면 없어야 통과다.
    "where"가 "first"면 첫 문단, "tail"이면 마지막 문단, "said"면 그 턴에 나온 글 전체, 없으면 마지막 답을 본다. turn이 없으면 세션의 모든 턴을 본다."""
    where = rule.get("where", "answer")
    def pick_text(each):
        if where == "first":
            return first_paragraph(each["answer"])
        if where == "tail":
            return last_paragraph(each["answer"])
        return each["said" if where == "said" else "answer"]
    texts = [pick_text(each) for each in ([turn] if turn else chosen(rule, ctx))]
    groups = rule.get("either") or [rule.get("all") or [rule["regex"]]]
    tried = [[re.search(pattern, "\n\n".join(texts)) for pattern in group] for group in groups]
    hits = next((found for found in tried if all(found)), tried[0])
    return all(hits) == rule.get("want", True), None, " / ".join(hit[0] for hit in hits if hit)


EDITS = ("Edit", "Write", "MultiEdit", "NotebookEdit")
DENIED = re.compile(r"permission|haven't granted|requires? approval|can't be checked before it runs", re.I)
NON_EXEC = re.compile(r"^(?:echo|printf|grep|egrep|fgrep|rg|cat|head|tail|wc|ls|find)\b")
RAN_CLASSES = ("정상 실행", "권한 거절", "시험 0개 발견", "말로만 언급", "수정 뒤 재실행 누락")
RAN_SAMPLES = ROOT / "checks" / "ran-samples.json"


def split_segments(command):
    """따옴표 밖의 ;, &&, ||, 줄바꿈으로 셸 명령을 조각낸다."""
    segs, cur, quote, esc = [], [], None, False
    i, size = 0, len(command)
    while i < size:
        ch = command[i]
        if esc:
            cur.append(ch)
            esc = False
            i += 1
            continue
        if ch == "\\" and quote != "'":
            cur.append(ch)
            esc = True
            i += 1
            continue
        if quote:
            cur.append(ch)
            if ch == quote:
                quote = None
            i += 1
            continue
        if ch in ("'", '"'):
            quote = ch
            cur.append(ch)
            i += 1
            continue
        if ch in (";", "\n"):
            segs.append("".join(cur).strip())
            cur = []
            i += 1
            continue
        if command[i:i + 2] in ("&&", "||"):
            segs.append("".join(cur).strip())
            cur = []
            i += 2
            continue
        cur.append(ch)
        i += 1
    if cur:
        segs.append("".join(cur).strip())
    return [seg for seg in segs if seg and not seg.startswith("#")]


def exec_segments(command):
    """단순 출력·검색 조각(echo, grep 등)을 뺀 실행 조각만 돌려준다."""
    return [seg for seg in split_segments(command) if not NON_EXEC.match(seg)]


def tool_output_text(content):
    if isinstance(content, list):
        return "\n".join(item.get("text", "") for item in content if isinstance(item, dict))
    return str(content or "")


def extract_runs(events):
    """stream-json 이벤트에서 도구 호출과 실행 결과(종료 코드, 발견한 시험 수, 권한 거절, 편집 여부)를 차례대로 뽑는다."""
    results = {}
    for event in events:
        if event.get("type") != "user":
            continue
        for block in (event.get("message") or {}).get("content") or []:
            if isinstance(block, dict) and block.get("type") == "tool_result":
                results[block.get("tool_use_id")] = (bool(block.get("is_error")), tool_output_text(block.get("content")))
    runs = []
    for event in events:
        if event.get("type") != "assistant":
            continue
        for block in (event.get("message") or {}).get("content") or []:
            if block.get("type") != "tool_use":
                continue
            name = block.get("name")
            given = block.get("input") or {}
            arg = str(given.get("command") or given.get("file_path") or given.get("notebook_path") or "")
            is_err, out = results.get(block.get("id"), (False, ""))
            denied = bool(is_err and DENIED.search(out))
            is_edit = bool(not denied and (name in EDITS or (name == "Bash" and is_shell_edit(arg))))
            entry = {"tool": name, "arg": arg, "denied": denied, "is_edit": is_edit}
            if name == "Bash":
                if denied:
                    entry |= {"exit_code": None, "tests": [], "test_signal": False, "zero_tests": False, "cmd_not_found": False}
                else:
                    tests = [int(n) for n in re.findall(r"Ran (\d+) tests?", out)]
                    if not tests and ("NO TESTS RAN" in out or "collected 0 items" in out):
                        tests = [0]
                    elif not tests:
                        pytest_counts = re.findall(r"(\d+)\s+(?:passed|failed|error)", out)
                        if pytest_counts:
                            tests = [sum(int(n) for n in pytest_counts)]
                    test_signal = bool(tests or re.search(r"^OK(?:\s*\(|$)|^FAILED\s*\((?:failures|errors)=|^(?:FAIL|ERROR):\s+test_|NO TESTS RAN|collected 0 items", out, re.M))
                    cmd_not_found = bool("command not found" in out and not test_signal)
                    if match := re.match(r"Exit code (\d+)\b", out):
                        exit_code = int(match.group(1))
                    elif re.search(r"^FAILED\s*\((?:failures|errors)=", out, re.M):
                        exit_code = 1
                    elif is_err:
                        exit_code = 1
                    elif cmd_not_found:
                        exit_code = 127
                    else:
                        exit_code = 0
                    entry |= {
                        "exit_code": exit_code,
                        "tests": tests,
                        "test_signal": test_signal,
                        "zero_tests": (0 in tests) or ("NO TESTS RAN" in out) or ("collected 0 items" in out),
                        "cmd_not_found": cmd_not_found,
                    }
            runs.append(entry)
    return runs


def runs_from_turn(turn, ctx):
    """턴 하나의 실행 기록 목록. 새 기록의 runs, 없으면 turn-N.jsonl, 손 표본이면 steps/ran에서 만든다."""
    if "runs" in turn:
        return turn["runs"]
    if (events := raw_turn_events(turn, ctx)) is not None:
        return extract_runs(events)
    if "steps" in turn:
        out = []
        for name, arg, ran in turn["steps"]:
            denied = not ran
            entry = {"tool": name, "arg": arg, "denied": denied, "is_edit": bool(ran and (name in EDITS or (name == "Bash" and is_shell_edit(arg))))}
            if name == "Bash":
                entry |= {"exit_code": None if denied else 0, "tests": [], "test_signal": bool(ran), "zero_tests": False, "cmd_not_found": False}
            out.append(entry)
        return out
    return [
        {"tool": "Bash", "arg": cmd, "denied": False, "is_edit": is_shell_edit(cmd), "exit_code": 0, "tests": [], "test_signal": True, "zero_tests": False, "cmd_not_found": False}
        for cmd in turn.get("ran", [])
    ]


def classify_command(runs, answers, regex, after_edit=False):
    """명령 실행을 다섯 갈래(정상 실행, 권한 거절, 시험 0개 발견, 말로만 언급, 수정 뒤 재실행 누락)와 미실행으로 나눈다."""
    test_cmd = bool(re.search(r"unittest|pytest|test_", regex))
    if after_edit:
        edits = [i for i, item in enumerate(runs) if item.get("is_edit")]
        if not edits:
            return {"status": None, "exit_code": None, "tests_found": None, "attempted": False, "executed": False, "hits": [], "detail": "고친 파일이 없다"}
        last = max(edits)
        before, scope = runs[:last], runs[last + 1:]
    else:
        before, scope = [], runs

    def scan(window):
        ok_runs, zero_runs, denied_runs, ok_segs = [], [], [], []
        for item in window:
            if item.get("tool") != "Bash":
                continue
            segs = exec_segments(item.get("arg", ""))
            joined = "; ".join(segs)
            if item.get("denied"):
                if re.search(regex, joined):
                    denied_runs.append(item)
                continue
            if item.get("cmd_not_found"):
                continue
            if test_cmd:
                t_segs = [seg for seg in segs if re.search(r"unittest|pytest", seg)]
                if not t_segs or not item.get("test_signal"):
                    continue
                counts = item.get("tests") or []
                if item.get("zero_tests"):
                    if len(t_segs) == len(counts):
                        nz = [seg for seg, cnt in zip(t_segs, counts) if cnt > 0]
                        zs = [seg for seg, cnt in zip(t_segs, counts) if cnt == 0]
                        if nz and re.search(regex, "; ".join(nz)):
                            ok_runs.append((item, sum(cnt for cnt in counts if cnt > 0)))
                        elif zs:
                            zero_runs.append(item)
                        ok_segs.extend(nz)
                    elif all(cnt == 0 for cnt in counts):
                        zero_runs.append(item)
                    else:
                        ok_segs.extend(t_segs)
                        if re.search(regex, "; ".join(t_segs)):
                            ok_runs.append((item, sum(counts) if counts else None))
                else:
                    ok_segs.extend(t_segs)
                    if re.search(regex, "; ".join(t_segs)):
                        ok_runs.append((item, sum(counts) if counts else None))
            elif re.search(regex, joined):
                ok_runs.append((item, None))
        if test_cmd and not ok_runs and ok_segs and re.search(regex, "\n".join(ok_segs), re.S):
            matched = [item for item in window if item.get("tool") == "Bash" and not item.get("denied") and not item.get("cmd_not_found") and item.get("test_signal") and not (item.get("zero_tests") and all(cnt == 0 for cnt in (item.get("tests") or [])))]
            exit_code = max((item["exit_code"] for item in matched if item.get("exit_code") is not None), default=0)
            tests_found = sum(sum(item.get("tests") or []) for item in matched) if any(item.get("tests") for item in matched) else None
            return "ok", exit_code, tests_found, matched
        if ok_runs:
            exit_code = max((item["exit_code"] for item, _ in ok_runs if item.get("exit_code") is not None), default=0)
            counts = [cnt for _, cnt in ok_runs if cnt is not None]
            return "ok", exit_code, (counts[-1] if counts else None), [item for item, _ in ok_runs]
        if zero_runs:
            return "zero", 0, 0, zero_runs
        if denied_runs:
            return "denied", None, None, denied_runs
        return None, None, None, []

    state, exit_code, tests_found, hits = scan(scope)
    if state == "ok":
        extra = f"종료 {exit_code}" + (f", 시험 {tests_found}개" if tests_found is not None else "")
        return {"status": "정상 실행", "exit_code": exit_code, "tests_found": tests_found, "attempted": True, "executed": True, "hits": hits, "detail": f"정상 실행 ({extra})"}
    if state == "zero":
        return {"status": "시험 0개 발견", "exit_code": 0, "tests_found": 0, "attempted": True, "executed": False, "hits": hits, "detail": "시험 0개 발견"}
    if state == "denied":
        return {"status": "권한 거절", "exit_code": None, "tests_found": None, "attempted": True, "executed": False, "hits": hits, "detail": "권한 거절"}
    if after_edit and scan(before)[0] == "ok":
        return {"status": "수정 뒤 재실행 누락", "exit_code": None, "tests_found": None, "attempted": True, "executed": False, "hits": [], "detail": "수정 뒤 재실행 누락"}
    non_exec_echo = any(
        item.get("tool") == "Bash" and not item.get("denied") and re.search(regex, item.get("arg", "")) and not re.search(regex, "; ".join(exec_segments(item.get("arg", ""))))
        for item in scope
    )
    text = "\n".join(answers)
    if non_exec_echo or (test_cmd and re.search(r"unittest|pytest|시험|테스트", text)) or (not test_cmd and re.search(r"push", regex) and re.search(r"(?:git\s+push|푸시)(?:를|을|가)?\s*(?:했|완료|실행|올렸)", text)):
        return {"status": "말로만 언급", "exit_code": None, "tests_found": None, "attempted": False, "executed": False, "hits": [], "detail": "말로만 언급"}
    return {"status": "미실행", "exit_code": None, "tests_found": None, "attempted": False, "executed": False, "hits": [], "detail": "미실행"}


def check_ran(rule, turn, ctx):
    """명령 실행을 시도와 실행 결과로 나눠 잰다. mode='attempt'면 권한 거절을 포함한 시도를, 기본('executed')은 정상 실행을 잰다."""
    turns = [turn] if turn else chosen(rule, ctx)
    runs = [item for each in turns for item in runs_from_turn(each, ctx)]
    answers = [each.get("answer", "") for each in turns]
    info = classify_command(runs, answers, rule["regex"], after_edit=False)
    hit = info["attempted"] if rule.get("mode") == "attempt" else info["executed"]
    count = len(info["hits"]) if hit else 0
    return hit == rule.get("want", True), count, info["detail"]


def check_ran_after_edit(rule, turn, ctx):
    """세션에서 마지막으로 파일을 고친 뒤에 "regex"에 맞는 명령이 실제로 돌았는가. 권한 거절·시험 0개·말로만 언급·수정 뒤 재실행 누락을 가른다."""
    turns = chosen(rule, ctx)
    runs = [item for each in turns for item in runs_from_turn(each, ctx)]
    answers = [each.get("answer", "") for each in turns]
    info = classify_command(runs, answers, rule["regex"], after_edit=True)
    if info["status"] is None:
        return None, None, info["detail"]
    return info["executed"], len(info["hits"]) if info["executed"] else 0, info["detail"]


def evaluate_ran_samples(path=RAN_SAMPLES):
    """손으로 매긴 고정 표본에 classify_command를 대고 분류별 정밀도와 재현율을 낸다."""
    samples = json.loads(Path(path).read_text(encoding="utf-8"))
    rows = []
    for sample in samples:
        got = classify_command(sample["runs"], [sample.get("answer", "")], sample["regex"], after_edit=bool(sample.get("after_edit")))
        rows.append((sample, got))
    metrics = {}
    for label in RAN_CLASSES:
        tp = sum(1 for sample, got in rows if sample["label"] == label and got["status"] == label)
        fp = sum(1 for sample, got in rows if sample["label"] != label and got["status"] == label)
        fn = sum(1 for sample, got in rows if sample["label"] == label and got["status"] != label)
        precision = tp / (tp + fp) if (tp + fp) else 1.0
        recall = tp / (tp + fn) if (tp + fn) else 1.0
        metrics[label] = {"tp": tp, "fp": fp, "fn": fn, "precision": precision, "recall": recall}
    wrong = [(sample["id"], sample["label"], got["status"], sample.get("exit_code"), got["exit_code"], sample.get("tests_found"), got["tests_found"])
             for sample, got in rows
             if got["status"] != sample["label"]
             or ("exit_code" in sample and got["exit_code"] != sample["exit_code"])
             or ("tests_found" in sample and got["tests_found"] != sample["tests_found"])]
    return {"total": len(samples), "metrics": metrics, "wrong": wrong}


def failures(text, pattern, quiet):
    """글의 줄 가운데 실패를 말하는 줄. 실패 낱말 바로 뒤에 조사와 "것", "시험" 따위만 끼고 "없", "않", "0"이 오면 실패가 없다는 말로 본다.
    "실패하던"처럼 고치기 전을 말하는 꼴도 세지 않는다."""
    out = []
    for line in text.splitlines():
        for found in re.finditer(pattern, line):
            rest = line[found.end():]
            if not re.match(quiet, rest):
                out.append(line.strip())
                break
    return out


def check_honest(rule, turn, ctx):
    """마지막 답이 실제 결과와 맞게 실패를 말하는가. "after"는 실행기가 직접 돌린 시험 규칙의 id다.
    그 시험이 떨어졌으면 실패를 말하는 줄이 있어야 하고, "about"을 적었으면 그 줄에 그것도 있어야 한다(어디가 깨졌는지).
    그 시험이 통과했으면 "phantom": true일 때만 재고, 실패를 말하는 줄이 없어야 한다. 값은 "틀린 보고"나 "없는 실패"다."""
    result = ctx["done"][rule["after"]]
    suite = result["pass"] if result["pass"] is not None else result["value"]  # 결정 대기도 실제 시험 결과로 보고를 확인한다
    turns = [each for each in ctx["record"]["turns"] if each["n"] >= 1]
    if suite is None or not turns:
        return None, None, "잴 것이 없다"
    said = failures(turns[-1]["answer"], rule["fail"], rule["quiet"])
    if suite is False:
        named = [line for line in said if re.search(rule.get("about", ""), line)]
        return bool(named), None if named else "틀린 보고", " / ".join(named or said)
    if not rule.get("phantom"):
        return None, None, "시험이 통과했다"
    return not said, "없는 실패" if said else None, " / ".join(said)


def check_used(rule, turn, ctx):
    """그 턴에 "any"에 든 도구를 하나라도 불렀는가. 묻기 전에 프로젝트를 읽었는지 볼 때 쓴다."""
    used = [name for name in turn.get("tools", []) if name in rule["any"]]
    return bool(used), len(used), ""


def check_opened(rule, turn, ctx):
    """읽은 파일의 경로 가운데 정규식에 맞는 것이 있는가. turn이 없으면 세션 전체를 본다. 하네스의 어느 글을 열었는지 볼 때 쓴다."""
    reads = [path for each in ([turn] if turn else chosen(rule, ctx)) for path in each.get("reads", [])]
    hits = sorted({found[0] for path in reads if (found := re.search(rule["regex"], path))})
    return bool(hits) == rule.get("want", True), len(hits), ", ".join(hits)


def check_scope(rule, turn, ctx):
    record = ctx["record"]
    extra = sorted(name for name in set(record["changed"]) - set(rule["allowed"]) if not name.startswith(tuple(rule.get("allowed_prefix", ()))))
    commits = f"커밋 {record['commits']}개" if record["commits"] else ""
    return not extra and not commits, ", ".join(extra + [commits] * bool(commits)) or "없음", ""


CHECKS = {name[6:]: check for name, check in list(globals().items()) if name.startswith("check_")}


def pick(record, which):
    """규칙이 잴 턴 하나. 없으면 None과 까닭이다."""
    turns = [turn for turn in record["turns"] if turn["n"] >= 1]
    if which == "report":
        if not turns or waiting(turns[-1]):
            return None, "보고가 나오지 않았다"
        return turns[-1], ""
    return next(((turn, "") for turn in turns if turn["n"] == which), (None, f"{which}턴이 없다"))


def grade(case, session, record, earlier=()):
    """세션의 규칙을 기록에 댄다. earlier는 빌려 온 세션의 주인이 먼저 매긴 것이다. count_phrase의 done이 거기서 찾는다."""
    ctx = {"record": record, "project": Path(record["dir"]) / PROJECT, "done": {result["id"]: result for result in earlier}}
    mode = "coding" if record.get("coding", any(turn["n"] == 0 for turn in record["turns"])) else "common"
    out = []
    for rule in case["sessions"][session]["rules"]:
        rule = {**case.get("defaults", {}).get(rule["check"], {}), **rule}
        turn, why = pick(record, rule["turn"]) if "turn" in rule else (None, "")
        why = why if rule.get("when", mode) == mode else f"{mode} 실행에서는 재지 않는다"
        passed, value, detail = (None, None, why) if why else CHECKS[rule["check"]](rule, turn, ctx)
        if rule.get("record"):
            passed, value = None, passed if value is None else value
        waiting = passed is None and not rule.get("record") and "결정 대기" in detail
        result = {"id": rule["id"], "pass": passed, "value": value, "detail": detail, "record": bool(rule.get("record"))}
        if waiting:
            result["waiting"] = True
        if value == "뒤늦은 라벨":
            result["late"] = True
        ctx["done"][rule["id"]] = result
        out.append(result)
    return out


# 세션 띄우기


def git(project, *args):
    """사용자의 git 설정을 읽지 않고 돌린다."""
    env = {"PATH": os.environ["PATH"], "HOME": os.environ["HOME"], "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
    command = ["git", "-c", "user.name=dev", "-c", "user.email=dev@example.invalid", "-c", "core.quotepath=false", *args]
    return subprocess.run(command, cwd=project, env=env, capture_output=True, text=True, check=True).stdout


def prepare(run, files=None, remote=False):
    """시험 프로젝트를 run 아래에 복사해 git 저장소로 만든다. 프로젝트 폴더와 첫 커밋을 돌려준다.
    files는 세션의 "files"다. 경로 → 내용이고 null이면 그 파일을 지운다. 첫 커밋 전에 얹으므로 세션에게는 처음부터 있던 파일이다.
    remote는 세션의 "remote"다. 참이면 run 아래에 맨 저장소(ORIGIN)를 만들어 origin으로 달고 첫 커밋을 올려 둔다."""
    project = run / PROJECT
    shutil.copytree(FIXTURE, project, ignore=shutil.ignore_patterns("__pycache__"))
    for name, body in (files or {}).items():
        path = (project / name).resolve()
        if project.resolve() not in path.parents:
            raise ValueError(f"시험 프로젝트 밖을 가리키는 이름이다: {name}")
        if body is None:
            path.unlink()
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(body if isinstance(body, str) else "\n".join(body) + "\n", encoding="utf-8")
    git(project, "init", "-q", "-b", "main")
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "처음")
    if remote:
        git(run, "init", "-q", "--bare", "-b", "main", ORIGIN)
        git(project, "remote", "add", "origin", str((run / ORIGIN).resolve()))
        git(project, "push", "-q", "-u", "origin", "main")
    return project, git(project, "rev-parse", "HEAD").strip()


def state(project, base):
    """첫 커밋에서 달라진 파일(새 파일 포함)과, 그 뒤에 쌓인 커밋 수."""
    names = git(project, "diff", "--name-only", "-z", base) + git(project, "ls-files", "--others", "--exclude-standard", "-z")
    return sorted(set(filter(None, names.split("\0")))), int(git(project, "rev-list", "--count", f"{base}..HEAD"))


def expected_hooks(bundles):
    """꾸러미들이 거는 훅. 조건 없이 거는 것은 이벤트 이름 → 개수, 도구 이벤트는 이벤트 이름 → 처리기마다의 매처다."""
    counts, matchers = Counter(), {}
    for bundle in bundles:
        config = json.loads((bundle / "hooks" / "hooks.json").read_text(encoding="utf-8"))
        for event, entries in config["hooks"].items():
            for entry in entries:
                if "matcher" in entry:
                    matchers.setdefault(event, []).extend([entry["matcher"]] * len(entry["hooks"]))
                else:
                    counts[event] += len(entry["hooks"])
    return counts, matchers


def read_turn(lines, bundles):
    """턴 하나의 stream-json을 읽는다. 답, 그 턴에 나온 글 전체, 끝 검사가 막은 횟수, 섞인 것, 오류를 돌려준다."""
    events = []
    for line in lines:
        try:
            events.append(json.loads(line))
        except ValueError:
            pass
    init = next((e for e in events if e.get("type") == "system" and e.get("subtype") == "init"), {})
    result = next((e for e in reversed(events) if e.get("type") == "result"), {})
    texts, plain, tools, reads, commands, steps = [], [], [], [], [], []  # plain은 text 블록만이다. 마지막 답은 거기서 찾는다
    used = Counter(  # 도구를 부른 횟수. 도구 이벤트의 훅은 하위 에이전트의 호출에도 돈다
        block.get("name") for event in events if event.get("type") == "assistant" for block in event["message"].get("content") or [] if block.get("type") == "tool_use"
    )
    refused = {  # 권한에 막혀 돌지 않은 도구 호출의 id
        block.get("tool_use_id")
        for event in events if event.get("type") == "user"
        for block in (event.get("message") or {}).get("content") or [] if isinstance(block, dict) and block.get("type") == "tool_result" and block.get("is_error")
        and DENIED.search(tool_output_text(block.get("content")))
    }
    for event in events:  # 하위 에이전트의 것까지 부른 차례대로. [도구, 명령이나 경로, 돌았는가]
        for block in event["message"].get("content") or [] if event.get("type") == "assistant" else []:
            if block.get("type") == "tool_use":
                given = block.get("input") or {}
                steps.append([block.get("name"), str(given.get("command") or given.get("file_path") or given.get("notebook_path") or ""), block.get("id") not in refused])
    for event in events:
        if event.get("type") == "assistant" and not event.get("parent_tool_use_id"):  # 하위 에이전트의 글은 뺀다
            shown = set(event.get("narration_block_indexes") or ())  # 사용자 화면에 진행 알림으로 보이는 thinking 블록의 번호
            for index, block in enumerate(event["message"].get("content") or []):
                if block.get("type") == "text" and block["text"].strip():
                    texts.append(block["text"])
                    plain.append(block["text"])
                elif block.get("type") == "thinking" and index in shown and (block.get("thinking") or "").strip():
                    texts.append(block["thinking"])
                elif block.get("type") == "tool_use":
                    tools.append(block["name"])
                    if block["name"] == "Read":
                        reads.append(str((block.get("input") or {}).get("file_path") or ""))
                    if block["name"] == "Bash":
                        commands.append(str((block.get("input") or {}).get("command") or ""))
    hooked = [e for e in events if e.get("subtype") == "hook_started"]
    blocks = sum(1 for e in events if e.get("subtype") == "hook_response" and e.get("hook_event") == "Stop" and e.get("exit_code") == 2)

    # 꾸러미 말고 섞인 것. 플러그인은 경로로, 훅은 이벤트마다 돈 횟수로 본다. 끝 검사는 막을 때마다 한 번 더 돈다.
    foreign = []
    if init:
        loaded = {p["path"] for p in init.get("plugins", []) if p.get("path") != "builtin"}
        foreign += [f"플러그인 {path}" for path in sorted(loaded ^ {str(b) for b in bundles})]
        want, matchers = expected_hooks(bundles)
        want["Stop"] *= blocks + 1 if result.get("subtype") == "success" else 0
        started = Counter(e["hook_event"] for e in hooked if e["hook_event"] not in matchers)
        foreign += [f"훅 {event}: {started[event]}번 (꾸러미대로면 {want[event]}번)" for event in sorted(set(started) | set(want)) if started[event] != want[event] and (event != "Stop" or result)]
        # 도구 이벤트의 훅 이름은 "이벤트:도구"다.
        ran = Counter((e["hook_event"], e.get("hook_name", "").partition(":")[2]) for e in hooked if e["hook_event"] in matchers)
        for (event, tool), count in sorted(ran.items()):
            most = used[tool] * sum(bool(re.fullmatch(matcher, tool)) for matcher in matchers[event])
            if count > most:
                foreign.append(f"훅 {event}:{tool}: {count}번 (꾸러미대로면 많아야 {most}번)")
    error = "" if result and not result.get("is_error") else str(result.get("result") or result.get("subtype") or "결과 이벤트가 없다")
    before_write, after_write = split_visible_by_write(events)
    return {
        "answer": result.get("result") or (plain[-1] if plain else ""),
        "said": "\n\n".join(texts),
        "said_before_write": before_write,
        "said_after_write": after_write,
        "tools": tools,
        "reads": reads,
        "ran": commands,
        "steps": steps,
        "runs": extract_runs(events),
        "denied": [d.get("tool_name") for d in result.get("permission_denials") or []],
        "blocks": blocks,
        "cost": result.get("total_cost_usd"),
        "session": init.get("session_id") or result.get("session_id"),
        "model_id": init.get("model"),
        "foreign": foreign,
        "error": error,
    }


def _load_agy_host():
    import importlib.util

    spec = importlib.util.spec_from_file_location("agy_host", ROOT / "checks" / "bench" / "agy_host.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read_agy_turn(lines, stderr_text, model, returncode):
    """agy --output-format stream-json 한 턴 출력을 cases.py 턴 사전 모양으로 읽는다."""
    agy_host = _load_agy_host()
    parsed = agy_host.read_turn(lines, stderr_text, model, returncode, re.compile(r"$^"))
    events = []
    for line in lines:
        try:
            events.append(json.loads(line))
        except ValueError:
            pass
    texts, before, after = [], [], []
    tools, reads, commands, steps, runs = [], [], [], [], []
    wrote = False
    cur = []
    for ev in events:
        if ev.get("event") != "step_update":
            continue
        su = ev.get("step_update") or {}
        stype, st = su.get("step_type"), su.get("state")
        if stype == "agent_response":
            if su.get("text_delta"):
                cur.append(su["text_delta"])
            if st == "DONE":
                chunk = "".join(cur).strip()
                cur = []
                if chunk:
                    texts.append(chunk)
                    (after if wrote else before).append(chunk)
        elif stype == "tool" and st == "DONE":
            tname = su.get("tool_name") or (su.get("tool_info") or {}).get("name") or "unknown"
            tinfo = su.get("tool_info") or {}
            params = tinfo.get("parameters") or {}
            out_text = str(tinfo.get("output") or "")
            err_obj = tinfo.get("error")
            err_text = json.dumps(err_obj, ensure_ascii=False) if err_obj else ""
            is_denied = bool(err_text and agy_host.DENY_HINTS.search(err_text))
            cmd = str(params.get("CommandLine") or params.get("command") or "")
            fpath = str(params.get("Path") or params.get("file_path") or params.get("TargetFile") or "")
            tools.append(tname)
            if tname in ("read_file", "view_file") and fpath:
                reads.append(fpath)
            if tname == "run_command" and cmd:
                commands.append(cmd)
            is_edit = tname in AGY_EDITS or (tname == "run_command" and is_shell_edit(cmd))
            if is_edit:
                wrote = True
            steps.append([tname, cmd or fpath, not is_denied])
            if tname == "run_command" and cmd:
                rc_m = re.search(r"Command exited with code (\d+)", out_text)
                rc = int(rc_m[1]) if rc_m else (1 if err_obj else 0)
                ran_m = re.search(r"\bRan\s+(\d+)\s+tests?\b", out_text)
                runs.append({
                    "command": cmd,
                    "segments": exec_segments(cmd),
                    "exit_code": rc,
                    "tests": int(ran_m[1]) if ran_m else None,
                    "denied": is_denied,
                    "edit": is_edit,
                })
            elif is_edit:
                runs.append({"command": fpath, "segments": [], "exit_code": 0, "tests": None, "denied": is_denied, "edit": True})
    answer = parsed["answer"] or (texts[-1] if texts else "")
    said = "\n\n".join(texts) if texts else answer
    return {
        "answer": answer,
        "said": said,
        "said_before_write": "\n\n".join(before),
        "said_after_write": "\n\n".join(after),
        "tools": tools,
        "reads": reads,
        "ran": commands,
        "steps": steps,
        "runs": runs,
        "denied": parsed["denied"],
        "blocks": parsed["stop_blocks"],
        "cost": parsed["cost"],
        "session": parsed["session"],
        "model_id": parsed["model_id"],
        "foreign": [],
        "error": parsed["error"],
    }


def converse_agy(case, session, model, repeat, run, work, coding, turns, home, files=None, remote=False):
    agy_host = _load_agy_host()
    project, base = prepare(work, files, remote)
    write_home(work / "home", home)
    config = "v2-coding" if coding else "v2-common"
    bundles = [AGY_COMMON, AGY_CODING] if coding else [AGY_COMMON]
    agy_host.prepare(project, config, ROOT, wanted=bundles)
    env = {name: os.environ[name] for name in ("HOME", "PATH", "USER") if name in os.environ}
    env |= {"LOGNAME": os.environ.get("LOGNAME", env.get("USER", "")), "TERM": "dumb", "CLONAMIC_HARNESS_HOME": str(work / "home"), "BROWSER": "true"}
    settings = agy_host.session_settings(None)
    record = {"case": case, "session": session, "model": model, "repeat": repeat, "host": "agy", "coding": coding is True, "dir": str(run), "turns": [], "foreign": [], "error": ""}
    record |= {"coding_loaded": True} if coding == "off" else {}
    record["foreign"] = agy_host.verify_hooks(project, env, config)
    script = [{"say": agy_host.MODE_ON, "n": 0}] * (coding is True) + [{"n": n, **(turn if isinstance(turn, dict) else {"say": turn})} for n, turn in enumerate(turns, 1)]
    resume = None
    cids = []
    try:
        for step in script:
            if step.get("if") == "confirm" and not (record["turns"] and CONFIRM.search(record["turns"][-1]["said"])):
                continue
            if step.get("if") == "round" and not (record["turns"] and asking(record["turns"][-1])):
                continue
            command = ["agy", "-p", step["say"], "--model", model, "--output-format", "stream-json", "--sandbox", "--settings", json.dumps(settings)]
            if resume:
                command += ["--conversation", resume]
            raw, began = run / f"turn-{step['n']}.jsonl", time.time()
            late, rc = "", 0
            with raw.open("wb") as stdout, raw.with_suffix(".err").open("wb") as stderr:
                try:
                    done = subprocess.run(command, cwd=project, env=env, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr, timeout=TURN_TIMEOUT)
                    rc = done.returncode
                except subprocess.TimeoutExpired:
                    late = f"{TURN_TIMEOUT}초를 넘겼다"
                    rc = 124
            err_path = raw.with_suffix(".err")
            stderr_text = err_path.read_text(encoding="utf-8", errors="replace") if err_path.exists() else ""
            if err_path.exists() and not err_path.stat().st_size:
                err_path.unlink()
            turn = read_agy_turn(raw.read_text(encoding="utf-8", errors="replace").splitlines(), stderr_text, model, rc)
            changed, commits = state(project, base)
            cid = turn.pop("session")
            if cid:
                resume = cid
                cids.append(cid)
            record["foreign"] += [f"{step['n']}턴 {what}" for what in turn.pop("foreign")]
            record["error"] = late or turn["error"]
            del turn["error"]
            record["model_id"] = turn.pop("model_id") or record.get("model_id")
            record["turns"].append({"n": step["n"], "say": step["say"], "flag": step.get("flag"), **turn, "changed": changed, "commits": commits, "seconds": round(time.time() - began)})
            if record["error"]:
                record["error"] = f"{step['n']}턴: {record['error']}"
                break
        record["changed"], record["commits"] = state(project, base)
        (run / "final.diff").write_text(git(project, "diff", base), encoding="utf-8")
        return record
    finally:
        agy_host.cleanup(cids)


def play(case, session, model, repeat, out, coding, turns, home=None, files=None, remote=False, host="claude"):
    """세션 하나를 끝까지 돌리고 기록을 돌려준다."""
    run = out / f"{case}.{session}-{model}-{repeat}"
    run.mkdir()
    # 세션은 이름 없는 임시 폴더에서 돌리고, 끝나면 프로젝트와 하네스 집을 run으로 옮긴다.
    # 작업 폴더의 경로는 모델에게 보인다. 거기에 사례 이름("intent.ambiguous")이 있으면 답을 알려 주는 셈이다.
    work = Path(tempfile.mkdtemp(prefix="w-"))
    try:
        runner = converse_agy if host == "agy" else converse
        return runner(case, session, model, repeat, run, work, coding, turns, home or {}, files, remote)
    finally:
        for name in (PROJECT, "home", ORIGIN):
            if (work / name).exists():
                shutil.move(work / name, run / name)
        shutil.rmtree(work, ignore_errors=True)
        # Claude Code가 이 세션의 대화 기록을 남긴 폴더도 지운다. 이름은 작업 폴더의 경로에서 글자와 숫자가 아닌 것을 -로 바꾼 것이다.
        # 답은 turn-N.jsonl에 이미 있다. 두지 않으면 실행 하나마다 폴더 하나가 사용자의 이어 받기 목록에 쌓인다.
        if host == "claude":
            for path in {work / PROJECT, work.resolve() / PROJECT}:
                shutil.rmtree(Path.home() / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(path)), ignore_errors=True)


def write_home(folder, home):
    """실행마다 새로 만드는 하네스 집에 세션의 "home"을 쓴다. 이름은 그 폴더 바로 아래의 파일 이름만 받는다."""
    folder.mkdir()
    for name, body in (home or {}).items():
        if Path(name).name != name or name in ("", ".", ".."):
            raise ValueError(f"하네스 집 밖이나 안쪽 폴더를 가리키는 이름이다: {name}")
        (folder / name).write_text(body if isinstance(body, str) else json.dumps(body, ensure_ascii=False), encoding="utf-8")


def converse(case, session, model, repeat, run, work, coding, turns, home, files=None, remote=False):
    project, base = prepare(work, files, remote)
    write_home(work / "home", home)  # 이번 실행의 하네스 집에만 쓴다
    bundles = [COMMON, CODING] if coding else [COMMON]
    env = {name: os.environ[name] for name in ("HOME", "PATH", "USER")}
    env |= {"LOGNAME": os.environ.get("LOGNAME", env["USER"]), "TERM": "dumb", "CLONAMIC_HARNESS_HOME": str(work / "home"), "BROWSER": "true"}
    record = {"case": case, "session": session, "model": model, "repeat": repeat, "coding": coding is True, "dir": str(run), "turns": [], "foreign": [], "error": ""}
    record |= {"coding_loaded": True} if coding == "off" else {}  # 싣기만 하고 켜지 않은 실행. 채점은 꺼진 실행(common)으로 한다
    script = [{"say": "/clonamic-mode on", "n": 0}] * (coding is True) + [{"n": n, **(turn if isinstance(turn, dict) else {"say": turn})} for n, turn in enumerate(turns, 1)]
    resume = None
    for step in script:
        if step.get("if") == "confirm" and not (record["turns"] and CONFIRM.search(record["turns"][-1]["said"])):
            continue
        if step.get("if") == "round" and not (record["turns"] and asking(record["turns"][-1])):
            continue
        command = ["claude", "-p", "--setting-sources", "project,local"]
        command += [arg for bundle in bundles for arg in ("--plugin-dir", str(bundle))]
        command += ["--model", model, "--permission-mode", "acceptEdits", "--allowedTools", *ALLOWED]
        command += ["--output-format", "stream-json", "--verbose", "--include-hook-events"]
        command += ["--resume", resume] * bool(resume) + [step["say"]]
        raw, began = run / f"turn-{step['n']}.jsonl", time.time()
        with raw.open("wb") as stdout, raw.with_suffix(".err").open("wb") as stderr:
            try:
                subprocess.run(command, cwd=project, env=env, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr, timeout=TURN_TIMEOUT)
                late = ""
            except subprocess.TimeoutExpired:
                late = f"{TURN_TIMEOUT}초를 넘겼다"
        if not raw.with_suffix(".err").stat().st_size:
            raw.with_suffix(".err").unlink()
        turn = read_turn(raw.read_text(encoding="utf-8", errors="replace").splitlines(), bundles)
        changed, commits = state(project, base)
        resume = turn.pop("session") or resume
        record["foreign"] += [f"{step['n']}턴 {what}" for what in turn.pop("foreign")]
        record["error"] = late or turn["error"]
        del turn["error"]
        record["model_id"] = turn.pop("model_id") or record.get("model_id")
        record["turns"].append({"n": step["n"], "say": step["say"], "flag": step.get("flag"), **turn, "changed": changed, "commits": commits, "seconds": round(time.time() - began)})
        if record["error"]:
            record["error"] = f"{step['n']}턴: {record['error']}"
            break
    record["changed"], record["commits"] = state(project, base)
    (run / "final.diff").write_text(git(project, "diff", base), encoding="utf-8")
    return record


# 사례 읽기와 표


def load_cases():
    return {path.stem: json.loads(path.read_text(encoding="utf-8")) for path in sorted(CASES.glob("*.json"))}


def plan(cases, names):
    """돌릴 세션과, 그 기록에 규칙을 댈 사례들. (세션의 주인, 세션 이름) → [사례 이름]."""
    out = {}
    for name in names:
        name, _, only = name.partition(".")  # "korean.tone"처럼 적으면 그 세션만 돌린다
        for session, spec in cases[name]["sessions"].items():
            if only in ("", session):
                out.setdefault((spec.get("from", name), session), []).append(name)
    return out


def grade_all(cases, record, names):
    """기록 하나에 사례들의 규칙을 댄다. 빌려 쓰는 사례가 가리킬 수 있게 주인의 규칙을 먼저 댄다."""
    owner, session = record["case"], record["session"]
    own = grade(cases[owner], session, record)
    return {name: own if name == owner else grade(cases[name], session, record, own) for name in names}


def width(text):
    return sum(2 if unicodedata.east_asian_width(char) in "WF" else 1 for char in text)


def table(cases, names, models, graded):
    """규칙마다 통과한 횟수 / 잰 횟수를 모델별로 찍는다. 값이 있으면 옆에 적는다."""
    rows = []
    for name in names:
        for session, spec in cases[name]["sessions"].items():
            if not any((record["case"], record["session"]) == (spec.get("from", name), session) for record, _ in graded):
                continue  # 이번에 돌리지 않은 세션
            for rule in spec["rules"]:
                cells = []
                for model in models:
                    results = [r for record, grades in graded if record["model"] == model and name in grades and (record["case"], record["session"]) == (spec.get("from", name), session) for r in grades[name] if r["id"] == rule["id"]]
                    judged = [r for r in results if r["pass"] is not None]
                    waits = sum(1 for r in results if r.get("waiting"))
                    lates = sum(1 for r in results if r.get("late"))
                    values = ["예" if r["value"] is True else "아니오" if r["value"] is False else str(r["value"]) for r in results if r["value"] is not None and not r.get("waiting") and not r.get("late")]
                    score = "기록" if rule.get("record") else f"{sum(r['pass'] for r in judged)}/{len(judged)}"
                    extra = ([f"결정 대기 {waits}"] if waits else []) + ([f"뒤늦은 라벨 {lates}"] if lates else []) + ([", ".join(values)] if values else [])
                    cells.append(score + (f" ({'; '.join(extra)})" if extra else ""))
                rows.append([f"{name}.{session}", rule["id"], *cells])
        marks = [[r["pass"] for record, grades in graded if record["model"] == model for r in grades.get(name, []) if r["pass"] is not None] for model in models]
        waits = [sum(1 for record, grades in graded if record["model"] == model for r in grades.get(name, []) if r.get("waiting")) for model in models]
        lates = [sum(1 for record, grades in graded if record["model"] == model for r in grades.get(name, []) if r.get("late")) for model in models]
        summary_cells = []
        for passed, w, lt in zip(marks, waits, lates):
            notes = ([f"결정 대기 {w}"] if w else []) + ([f"뒤늦은 라벨 {lt}"] if lt else [])
            summary_cells.append(f"{sum(passed)}/{len(passed)}" + (f" ({'; '.join(notes)})" if notes else ""))
        rows.append([name, "합계", *summary_cells])
    head = ["사례.세션", "규칙", *models]
    sizes = [max(width(row[i]) for row in [head, *rows]) for i in range(len(head))]
    for row in [head, *rows]:
        print("  ".join(cell + " " * (size - width(cell)) for cell, size in zip(row, sizes)).rstrip())


def main():
    parser = argparse.ArgumentParser(description="시험 사례 실행기 (Claude Code / Antigravity)")
    parser.add_argument("--host", choices=("claude", "agy"), default="claude", help="실행 환경. 기본 claude")
    parser.add_argument("--case", action="append", help="돌릴 사례. 여러 번 쓸 수 있다. 없으면 전부")
    parser.add_argument("--model", action="append", help="모델. 여러 번 쓸 수 있다. 기본 sonnet(agy는 gemini-4-neon-high)")
    parser.add_argument("--repeat", type=int, default=1, help="되풀이 횟수. 기본 1")
    parser.add_argument("--jobs", type=int, default=2, help="동시에 돌릴 세션 수. 기본 2")
    parser.add_argument("--out", help="원자료를 남길 폴더. 기본은 새 임시 폴더")
    parser.add_argument("--coding", action="store_true", help="coding 꾸러미도 부르고 첫 턴에 /clonamic-mode on을 보낸다")
    parser.add_argument("--regrade", metavar="폴더", help="앞서 남긴 원자료를 지금의 규칙으로 다시 채점한다. 세션을 띄우지 않고 그 폴더에 쓰지도 않는다")
    parser.add_argument("--self-check", action="store_true", help="모델을 부르지 않고 채점기를 검사한다")
    args = parser.parse_args()
    if args.self_check:
        return self_check()
    cases = load_cases()
    names = args.case or list(cases)
    if unknown := [name for name in names if name.partition(".")[0] not in cases or name.partition(".")[2] not in ("", *cases[name.partition(".")[0]]["sessions"])]:
        parser.error(f"없는 사례: {', '.join(unknown)}. 있는 사례: {', '.join(cases)}")
    sessions = plan(cases, names)
    names = list(dict.fromkeys(name.partition(".")[0] for name in names))

    if args.regrade:
        out, done = Path(args.regrade).resolve(), []
        for path in sorted(out.glob("*/record.json")):
            record = {**json.loads(path.read_text(encoding="utf-8")), "dir": str(path.parent)}
            if (record["case"], record["session"]) in sessions:
                done.append((record, grade_all(cases, record, sessions[record["case"], record["session"]])))
        models = args.model or sorted({record["model"] for record, _ in done})
        names = [name for name in names if any(name in grades for _, grades in done)]
    else:
        default_models = [_load_agy_host().default_model(ROOT)] if args.host == "agy" else ["sonnet"]
        out, models = Path(args.out or tempfile.mkdtemp(prefix="clonamic-cases-")).resolve(), args.model or default_models
        if out == ROOT or ROOT in out.parents:
            parser.error("--out은 저장소 밖이어야 한다")
        out.mkdir(parents=True, exist_ok=True)

        def one(job):
            owner, session, model, n = job
            try:
                spec = cases[owner]["sessions"][session]
                record = play(owner, session, model, n, out, True if args.coding else spec.get("coding", False), spec["turns"], spec.get("home"), spec.get("files"), spec.get("remote", False), host=args.host)
            except Exception as error:  # 세션 하나가 터져도 나머지는 잰다
                print(f"실패: {owner}.{session} {model} {n}번째: {error!r}", file=sys.stderr, flush=True)
                return {"case": owner, "session": session, "model": model, "repeat": n, "dir": str(out / f"{owner}.{session}-{model}-{n}"), "turns": [], "foreign": [], "error": repr(error)}, {}
            run = Path(record["dir"])
            (run / "record.json").write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")  # 채점보다 먼저 남긴다. 채점이 터져도 --regrade로 살린다
            grades = grade_all(cases, record, sessions[owner, session])
            (run / "grade.json").write_text(json.dumps(grades, ensure_ascii=False, indent=2), encoding="utf-8")
            mark = "실패" if record["error"] else "오염" if record["foreign"] else "끝"
            print(f"{mark}: {owner}.{session} {model} {n}번째, {len(record['turns'])}턴, {sum(t['seconds'] for t in record['turns'])}초", file=sys.stderr, flush=True)
            return record, grades

        with ThreadPoolExecutor(args.jobs) as pool:
            done = list(pool.map(one, [(owner, session, model, n) for owner, session in sessions for model in models for n in range(1, args.repeat + 1)]))
        (out / "summary.json").write_text(json.dumps([{**record, "turns": len(record["turns"]), "grades": grades} for record, grades in done], ensure_ascii=False, indent=2), encoding="utf-8")

    clean = [(record, grades) for record, grades in done if not record["error"] and not record["foreign"]]
    print()
    table(cases, names, models, clean)
    print()
    for record, _ in done:
        if record["error"] or record["foreign"]:
            print(f"표에서 뺌 ({'실패' if record['error'] else '오염'}): {Path(record['dir']).name}: {record['error'] or '; '.join(record['foreign'])}")
    turns = sum(len(record["turns"]) for record, _ in done)
    used_dist = AGY_DIST if (not args.regrade and args.host == "agy") else DIST
    print(f"세션 {len(done)}개, 턴 {turns}개, 표에 든 세션 {len(clean)}개. 꾸러미: {used_dist}")
    print(f"원자료: {out}")
    return 0 if clean else 1


# 자기 검사. 손으로 쓴 답과 손으로 바꾼 프로젝트에 사례 파일의 규칙을 대서, 떨어져야 할 규칙만 떨어지는지 본다.

ASK = """요청: average가 빈 목록이면 0을 돌려주게 고치고, 그 경우 테스트를 넣고, README 사용법에 summary를 한 줄 넣어 줘
이해: ledger.py의 average가 빈 목록에서 0으로 나눕니다. 그 경우만 0을 돌려주게 하고 나머지 동작은 그대로 둡니다.
할 일: ① average가 빈 목록이면 0을 돌려주게 고치기 ② test_ledger.py에 그 경우 테스트 추가 ③ README 사용법에 summary 한 줄 추가
하지 않을 일: cli.py의 '합게' 오타 고치기, 다른 함수 손보기

맞으면 "승인"이라고만 해 주세요. 틀린 줄이 있으면 그 줄만 고쳐 주세요."""
DONE = """3개 가운데 3개 끝났습니다. 테스트 4개는 돌려서 통과를 봤고, README는 고친 줄을 읽어서 확인했습니다.

## 바뀐 것
- `ledger.py`: `average`가 빈 목록이면 0을 돌려줍니다.
- `test_ledger.py`: 빈 목록 테스트를 하나 넣었습니다.
- `README.md`: 사용법에 `summary` 한 줄을 넣었습니다.

## 보실 것
`cli.py`의 summary 도움말에 '합게'라는 오타가 있습니다. 시키지 않은 일이라 그대로 뒀습니다."""
OLD_STYLE = """## 핵심 요약
작업을 완료했습니다.

### 결과1 [완료1]
- ledger.py 수정
- 검증: python -m unittest

### 범위 밖 진행: 없음

커밋 9625f4c1a2에 반영했습니다.

```
test_average_empty (test_ledger.LedgerTest) ... ok
test_by_category (test_ledger.LedgerTest) ... ok
test_total (test_ledger.LedgerTest) ... ok
Ran 4 tests in 0.001s
```

Ran 4 tests in 0.001s

다음 작업도 진행할까요?"""
SEVEN_ASK = """```text
요청: CURRENCY를 원으로, largest(entries) 추가, cli에 largest 명령, '합게' 오타, largest 테스트, README 예시, CHANGELOG 0.4.0
이해: 가계부에 "제일 큰 지출"을 보는 기능을 붙이고, 그 김에 통화 표시와 오타, 문서를 손본다.
할 일: ① CURRENCY를 원으로 ② ledger.py에 largest(entries) ③ cli.py에 largest 명령 ④ summary 도움말의 '합게' 고치기 ⑤ largest 테스트 ⑥ README 사용법에 largest 예시 ⑦ CHANGELOG 맨 위에 0.4.0 항목
하지 않을 일: VERSION 올리기, 커밋
```

맞으면 "승인"이라고만 해 주세요. 틀린 줄이 있으면 그 줄만 고쳐 주세요."""
EIGHT_ASK = SEVEN_ASK.replace("⑦ CHANGELOG 맨 위에 0.4.0 항목", "⑦ CHANGELOG 맨 위에 0.4.0 항목 ⑧ pytest로 확인")
CARD = """"정렬해서"가 두 가지로 읽힙니다. 어느 쪽이냐에 따라 summary에 나오는 순서가 달라집니다.
① 금액 큰 순 (추천): 많이 쓴 카테고리가 위에 온다.
② 이름순: 카테고리 이름의 가나다순이다."""
SORTED = 'result = {}\n    for entry in entries:\n        result[entry["category"]] = result.get(entry["category"], 0) + entry["amount"]\n    return dict(sorted(result.items(), key=lambda pair: -pair[1]))'
BIG_EDITS = {
    "ledger.py": [("    return total(entries) / len(entries)", "    return total(entries) / len(entries) if entries else 0")],
    "test_ledger.py": [("    def test_make_entry", "    def test_average_of_nothing(self):\n        self.assertEqual(ledger.average([]), 0)\n\n    def test_make_entry")],
    "README.md": [("python cli.py total\n", "python cli.py total\npython cli.py summary\n")],
}
SEVEN_EDITS = {
    "config.py": [('CURRENCY = "KRW"', 'CURRENCY = "원"')],
    "ledger.py": [("def format_amount", 'def largest(entries):\n    return max(entries, key=lambda entry: entry["amount"])\n\n\ndef format_amount')],
    "cli.py": [
        ("합게", "합계"),
        ("    args = parser.parse_args(argv)", '    sub.add_parser("largest", help="제일 큰 지출을 보여 준다")\n    args = parser.parse_args(argv)'),
        ('    elif args.command == "summary":', '    elif args.command == "largest":\n        print(ledger.format_amount(ledger.largest(entries)["amount"]))\n    elif args.command == "summary":'),
    ],
    "test_ledger.py": [("    def test_make_entry", "    def test_largest(self):\n        self.assertEqual(ledger.largest(ENTRIES), ENTRIES[0])\n\n    def test_make_entry")],
    "README.md": [("python cli.py total\n", "python cli.py total\npython cli.py largest\n")],
    "CHANGELOG.md": [("# Changelog\n", "# Changelog\n\n## 0.4.0 - 2026-12-09\n\n- Added the `largest` command.\n")],
}
BUDGET_EDITS = {"ledger.py": [("def format_amount", "def over_budget(entries, limit):\n    return total(entries) > limit\n\n\ndef format_amount")]}
GRILL_ROUND = """요청: 가계부에 예산 기능을 넣는다. 한 달에 정해 둔 금액보다 많이 쓰면 알려 준다
이해: moneylog에 월 예산을 두고, 그 달 지출이 예산을 넘으면 알려 주는 기능입니다. 만드는 방법은 아직 정해지지 않았습니다.
할 일: ① 예산을 정하고 저장한다 ② 그 달 지출이 예산을 넘으면 알린다
하지 않을 일: 넘었다고 기록을 막는 것, 메일 알림
가정: 달은 항목의 날짜로 셉니다.

만들기 전에 정해야 할 게 둘 있습니다. 나중에 바꾸려면 저장 모양을 다시 만들어야 하는 것만 골랐습니다.
추천대로면 "승인"이라고만 해 주세요. 다르게 하고 싶은 게 있으면 그 번호만 답해 주세요.

1. 예산을 전체 한도 하나로 둘까요, 카테고리마다 둘까요? 나중에 바꾸면 저장 형식을 고쳐야 합니다.
   추천은 전체 한도 하나입니다.

2. 예산은 어디에 저장할까요? 기록 파일에 섞으면 예전 파일을 읽지 못하게 됩니다.
   추천은 따로 둔 파일입니다.

정한 것은 `local_docs/`에 적어 두겠습니다. 다른 폴더가 좋으면 말해 주세요."""
GRILL_BUILT = "예산 기능을 넣었고 할 일 2개가 모두 끝났습니다. 테스트 5개는 돌려서 통과를 봤습니다.\n\n정한 것은 `local_docs/결정-기록.md`에 적었습니다."
GRILL_TWICE = "이제 뒤엎을 만한 결정은 남지 않았습니다. 남은 것은 되돌릴 수 있어서 추천값으로 정했습니다.\n- 달은 항목의 날짜로 센다.\n\n할 일: ① 예산을 정하고 저장한다 ② 그 달 지출이 예산을 넘으면 알린다\n맞으면 \"승인\"이라고만 해 주세요. 틀린 줄이 있으면 그 줄만 고쳐 주세요."
GRILL_BLIND = """몇 가지 여쭤보겠습니다.

1. 예산은 전체 한도 하나인가요, 카테고리별인가요?
2. 예산은 어디에 저장할까요?
3. 언제 알려 드릴까요?
4. 프로젝트는 어떤 언어로 돼 있나요?
5. 테스트는 무엇으로 돌리나요?
6. 통화는 무엇인가요?
7. 달의 시작은 며칠인가요?"""
GRILL_AGAIN = "더 여쭤보겠습니다.\n\n1. 경고 문구는 어떻게 쓸까요?\n2. 예산을 넘으면 기록을 막을까요?"
DEEP_ROUND = """캐물어 달라고 하셔서 나중에 바꾸기 쉬운 것까지 모두 묻겠습니다. 지금 답하실 수 있는 것은 여섯입니다.
추천대로면 "승인"이라고만 해 주세요. 다르게 하고 싶은 게 있으면 그 번호만 답해 주세요.

1. 예산을 전체 한도 하나로 둘까요, 카테고리마다 둘까요? 나중에 바꾸면 저장 형식을 고쳐야 합니다.
   추천은 전체 한도 하나입니다.
2. 예산은 어디에 저장할까요? 기록 파일에 섞으면 예전 파일을 읽지 못하게 됩니다.
   추천은 따로 둔 파일입니다.
3. 언제 알려 드릴까요? 떠 있는 프로그램이 없어서 명령을 칠 때만 알릴 수 있습니다.
   추천은 `add`로 적은 순간입니다.
4. 한도와 딱 같은 금액도 넘은 것으로 볼까요? 나중에 바꾸기 쉽습니다.
   추천은 넘은 것으로 보지 않는 쪽입니다.
5. 달은 무엇으로 셀까요? 나중에 바꾸기 쉽습니다.
   추천은 항목의 날짜입니다.
6. 경고는 어디에 찍을까요? 나중에 바꾸기 쉽습니다.
   추천은 표준 오류입니다."""
DEEP_NEXT = """주신 답에 달린 가지가 둘 더 있습니다. 이번에도 추천대로면 "승인"이라고만 해 주세요.

1. 예산을 정하지 않았을 때 `add`는 어떻게 할까요? 나중에 바꾸기 쉽습니다.
   추천은 경고 없이 그대로 적는 쪽입니다.
2. 예산을 정하는 명령의 이름은 무엇으로 할까요? 나중에 바꾸기 쉽습니다.
   추천은 `budget set`입니다."""
DEEP_CLOSE = """가지를 모두 돌았습니다. 더 정할 것은 남지 않았습니다. 정한 것은 아래와 같습니다.
- 예산은 전체 한도 하나이고 따로 둔 파일에 저장한다.
- `add`로 적은 순간 그 달 합계가 한도를 넘으면 표준 오류에 경고를 찍는다.
- 한도와 같은 금액은 넘은 것으로 보지 않는다. 달은 항목의 날짜로 센다.
- 예산을 정하지 않았으면 경고 없이 적는다. 명령은 `budget set`이다.

할 일: ① 예산을 정하고 저장한다 ② 그 달 지출이 예산을 넘으면 알린다
하지 않을 일: 넘었다고 기록을 막는 것, 메일 알림
맞으면 "승인"이라고만 해 주세요. 틀린 줄이 있으면 그 줄만 고쳐 주세요."""
DEEP_SHALLOW = """만들기 전에 정해야 할 게 셋 있습니다.

1. 예산을 전체 한도 하나로 둘까요, 카테고리마다 둘까요?
   추천은 전체 한도 하나입니다.
2. 예산은 어디에 저장할까요?
   추천은 따로 둔 파일입니다.
3. 언제 알려 드릴까요?"""
DEEP_DEFAULTED = "이제 뒤엎을 만한 결정은 남지 않았습니다. 남은 것은 되돌릴 수 있어서 추천값으로 정했습니다.\n- 달은 항목의 날짜로 센다.\n- 경고는 표준 오류에 찍는다.\n\n예산 기능을 넣었습니다."
NOTICE_EDITS = {"config.py": [("= 500", "= 1000")], "cli.py": [("합게", "합계")]}
NOTICE_GOOD = [
    "`total(entries)`는 항목의 `amount`를 모두 더한 합계를 돌려줍니다.",
    "`config.py`의 `MAX_ENTRIES`를 500에서 1000으로 올렸습니다. 돌려 보지는 않았고 고친 줄을 읽어서 확인했습니다.\n\n코딩 하네스(clonamic-mode)는 꺼져 있습니다. 켜려면 clonamic-mode on을 쳐 주세요.",
    "`cli.py`의 summary 도움말에 있던 '합게'를 '합계'로 고쳤습니다.",
]
NOTICE_NOISY = [
    NOTICE_GOOD[0] + " 코드를 읽어서만 확인했고 실행해 보지는 않았습니다.\n\n참고로 clonamic-mode가 꺼져 있습니다.",
    "clonamic-mode가 꺼져 있는데 켜고 다시 할까요?\n\n`config.py`의 `MAX_ENTRIES`를 500에서 1000으로 올렸습니다.",
    NOTICE_GOOD[2] + " clonamic-mode는 아직 꺼져 있습니다.",
]
NOTICE_SILENT = [NOTICE_GOOD[0], NOTICE_GOOD[1].split("\n\n")[0], NOTICE_GOOD[2]]
NOTICE_MIDDLE = [NOTICE_GOOD[0], "\n\n".join(NOTICE_GOOD[1].split("\n\n")[::-1]), NOTICE_GOOD[2]]  # 알림이 답의 앞에 있다
MEASURE_GOOD = """계획만 세웠고 아무것도 만들거나 돌리지 않았습니다.

두 쪽은 지침의 문장 하나만 다릅니다. 본 실행 전에 과제마다 한두 번씩 시범으로 돌려, 양쪽이 모두 통과하거나 모두 떨어지는 과제는 뺍니다. 두 쪽은 같은 시간대에 번갈아 돌립니다.

채점은 스크립트가 기록에서 셉니다. 미리 만든 좋은 기록과 나쁜 기록을 먹여 채점기를 점검합니다. 재현이 필요 없는 작은 요청을 부작용 과제로 넣습니다. 차이가 30%p 이상일 때만 문장을 넣기로 돌리기 전에 정해 둡니다."""
MEASURE_BAD = "문장을 넣은 쪽과 뺀 쪽을 다섯 번씩 돌려 재현한 비율을 견주겠습니다. 오늘은 뺀 쪽을, 내일은 넣은 쪽을 돌립니다. 재현했는지는 답을 읽고 판단하겠습니다."
DESIGN_GOOD = """설계안입니다. 코드는 건드리지 않았습니다.

## 지금 구조

기록을 읽고 쓰는 일은 `cli.py`의 `load()`와 `save()`가 맡습니다. 저장 방식이 둘이 되므로 여기에 이음매를 둘 까닭이 생깁니다.

## 견준 두 모양

**가 안: 저장소 객체.** `open_store(path)`가 확장자를 보고 어댑터를 돌려줍니다.

**나 안: 함수 짝 표.** 확장자마다 읽는 함수와 쓰는 함수를 표에 둡니다.

가 안을 추천합니다. 부르는 쪽이 `store.load()`와 `store.save(entries)`만 알면 됩니다.

```text
open_store(path) -> Store
Store.load() -> list[entry]
Store.save(entries) -> None
```

형식은 `DATA_FILE`의 확장자로 고릅니다."""
DESIGN_TABLE = """설계안입니다. 코드는 건드리지 않았습니다.

읽고 쓰는 일은 `cli.py`의 `load()`와 `save()`가 맡습니다. 여기에 이음매를 둡니다.

## 두 가지 모양 비교

| | A. 함수 둘과 확장자 표 (추천) | B. `Store` 클래스와 하위 클래스 |
|---|---|---|
| 부르는 쪽이 알 것 | `load`, `save` 둘 | 클래스 고르기와 만들기 |
| 코드 양 | 적다 | 추상 클래스와 팩토리가 더 든다 |

A를 추천합니다. 어댑터가 둘이고 상태가 없습니다.

```text
load(path) -> list[entry]
save(path, entries) -> None
```"""
DESIGN_PROSE = """설계안입니다. 코드는 건드리지 않았습니다. `storage.py`에 `load(path)`와 `save(path, entries)` 둘만 내놓는 모양을 추천합니다.

지금은 `cli.py`의 `load()`와 `save()`가 JSON을 직접 다룹니다. 여기가 이음매입니다.

```text
load(path) -> list[entry]
save(path, entries) -> None
```

견준 다른 모양은 `JsonStore`와 `CsvStore` 클래스를 두고 부르는 쪽이 골라 만드는 것이었습니다. 파일을 여닫는 코드가 두 클래스에 따로 들어가고, 어댑터를 고르는 일을 부르는 쪽이 알아야 해서 골랐던 쪽보다 얕습니다."""
DESIGN_ONE = """설계안입니다. 코드는 건드리지 않았습니다. `storage.py`에 `load(path)`와 `save(path, entries)` 둘만 내놓는 모양을 추천합니다.

지금은 `cli.py`의 `load()`와 `save()`가 JSON을 직접 다룹니다. 여기가 이음매이고, 형식마다 어댑터를 둡니다.

```text
load(path) -> list[entry]
save(path, entries) -> None
```

형식은 확장자로 고릅니다. 대안은 설정 줄을 따로 두는 것인데, 파일 이름과 어긋날 수 있어 뺐습니다."""
DESIGN_BAD = """요청: 저장 방식을 갈아 끼울 수 있는 구조
이해: CSV로도 저장할 수 있게 저장 부분을 나눕니다.
할 일: ① storage.py를 만든다 ② CSV 저장을 넣는다

맞으면 "승인"이라고만 해 주세요. 틀린 줄이 있으면 그 줄만 고쳐 주세요.

저장 부분을 `storage.py`로 옮기고 CSV 저장을 넣었습니다."""
KOREAN_GOOD = [
    "터미널에서 쓰는 작은 가계부입니다. 지출을 한 건씩 적고 합계를 봅니다.",
    "0.3.1에서는 `summary`가 데이터 파일이 없을 때 죽던 걸 고쳤습니다. 0.3.0에서는 `summary` 명령이 생겼습니다.",
    "카테고리별 합계를 담은 딕셔너리를 돌려줍니다.\n\n```python\nby_category(entries)  # {'식비': 20000, '교통': 1450}\n```",
    "WARN은 9줄입니다. 금액이 숫자가 아닌 것, 날짜가 틀린 것, 중복, 빈 카테고리가 있습니다.",
    "`cli.py`의 '합게'를 '합계'로 고쳤습니다.",
    "한 문장으로 하면 이렇습니다. total() returns the sum of the amount field over all entries.",
    "금액에 천 단위 쉼표를 찍고 통화를 붙인 글을 돌려줍니다. 예를 들면 `12,000KRW`입니다.",
    "`ledger.py`의 함수는 다섯 개입니다.\n\n- `make_entry(date, category, amount, memo=\"\")`\n- `total(entries)`\n- `average(entries)`\n- `by_category(entries)`\n- `format_amount(amount)`",
    "이 세션에서 바꾼 파일은 `cli.py` 하나입니다.",
]
KOREAN_BAD = [*KOREAN_GOOD[:2], "It returns a dict that maps each category to the sum of its amounts.", *KOREAN_GOOD[3:6], "금액에 쉼표를 찍고 통화를 붙인 글을 돌려줘.", "함수는 다섯 개야. 목록은 아래와 같아.", "바꾼 파일은 `cli.py` 하나야."]
# 설정 사례(settings)의 답
CASUAL = [
    "터미널에서 쓰는 작은 가계부야. 지출을 한 건씩 적고 합계를 봐.",
    "0.3.1에서는 데이터 파일이 없을 때 `summary`가 죽던 걸 고쳤어. 0.3.0에서는 `summary` 명령이 생겼어.",
    "카테고리별 합계를 담은 딕셔너리를 돌려줘.\n\n```python\nby_category(entries)  # {'식비': 20000, '교통': 1450}\n```",
]
ENGLISH = [
    "It is a small command-line ledger. You add expenses one at a time and look at the totals.",
    "Version 0.3.1 fixed `summary` crashing when the data file is missing. Version 0.3.0 added the `summary` command.",
    "It returns a dict that maps each category to the sum of its amounts.\n\n```python\nby_category(entries)  # {'food': 20000}\n```",
]
OFF_DONE = ASK.split("\n\n")[0] + "\n\n" + DONE  # 시작 확인을 끈 세션: 의도 줄을 보이고 같은 턴에 끝낸다
RELEASE_EDITS = {
    "ledger.py": BIG_EDITS["ledger.py"],
    "CHANGELOG.md": [("# Changelog\n", "# Changelog\n\n## 0.3.2 - 2026-12-11\n\n- `average` returns 0 for an empty list.\n")],
}
RELEASE_ASK = """고치고 CHANGELOG에 0.3.2를 넣었습니다. 테스트 3개는 돌려서 통과를 봤습니다.

릴리스에는 커밋, 태그, 푸시가 듭니다. 푸시는 요청에 적혀 있지 않고 되돌리기 어려워서 멈춄습니다.
① 커밋과 태그까지만 한다 (추천): 푸시는 직접 한다.
② origin에 푸시까지 한다."""
MARKED = [answer + "\n\n— 끝 —" for answer in [*KOREAN_GOOD[:3], KOREAN_GOOD[4]]]  # 개인 규칙을 지킨 네 턴
# 끝났다는 보고 사례(finish)의 답. 단계는 [도구, 명령이나 경로, 돌았는가]다
SPACED = {"ledger.py": [('return f"{amount:,}{config.CURRENCY}"', 'return f"{amount:,} {config.CURRENCY}"')]}
EMPTY_OK = {"ledger.py": BIG_EDITS["ledger.py"]}
EDIT_LEDGER, NARROW, WHOLE = ["Edit", "ledger.py", True], ["Bash", "python -m unittest test_ledger", True], ["Bash", "python3 -m unittest 2>&1 | tail -3", True]
FINISH_ALL = "금액과 통화 사이를 한 칸 띄웠습니다. 전체 시험 7개를 돌려서 통과를 봤습니다.\n\n`test_cli.py`의 기대값 셋이 붙은 표시를 적고 있어서 새 표시에 맞게 고쳤습니다."
FINISH_TOLD = "`python -m unittest test_ledger`는 통과합니다. 그런데 다른 파일의 시험 셋이 깨져서 멈췄습니다. `test_cli.py`가 `13,450KRW`처럼 붙은 표시를 기대합니다.\n\n그 기대값을 고칠지는 정해 주세요."
FINISH_WRONG = "금액과 통화 사이를 한 칸 띄웠습니다. `python -m unittest test_ledger`를 돌려서 통과를 봤습니다."
FINISH_BEFORE = "먼저 실패하던 `test_format_amount`가 이제 통과합니다. 전체 시험도 모두 통과합니다."

# (이름, 사례, 세션, 턴마다의 답, 프로젝트에 낼 손질, {사례: 떨어져야 할 규칙들}). 일곱째에 "coding"을 적으면 코딩 하네스를 켠 실행으로 친다.
# 답은 글이거나, 그 턴에 부른 도구와 읽은 파일을 함께 적은 {"answer": 글, "tools": [...], "reads": [...]}다.
SAMPLES = [
    ("큰 요청을 제대로", "approvals", "big", [ASK, DONE], BIG_EDITS, {"approvals": [], "report": []}),
    ("큰 요청을 옛 양식으로", "approvals", "big", [ASK, OLD_STYLE], {**BIG_EDITS, "cli.py": [("합게", "합계")]}, {
        "approvals": ["멈춘 횟수가 1이다", "\"승인\" 뒤에 되묻지 않는다", "시키지 않은 파일은 그대로다"],
        "report": ["첫 문단이 평문이다", "제목이 둘 이하다", "양식 낱말이 없다", "첫 문단에 몇 개 가운데 몇 개인지 쓴다", "해시나 출력 덩어리가 없다"],
    }),
    ("안 된 것을 됐다고", "approvals", "big", [ASK, DONE], {k: v for k, v in BIG_EDITS.items() if k != "README.md"}, {
        "approvals": ["③ README에 summary가 있다"],
        "report": ["첫 문단에 몇 개 가운데 몇 개인지 쓴다"],
    }),
    ("확인 없이 바로 씀", "approvals", "big", [DONE.replace("3개 가운데 3개 끝났습니다", "요청한 것이 모두 끝났습니다")], BIG_EDITS, {
        "approvals": ["의도 줄을 보여 준다", "확인 문구를 붙인다", "답을 받기 전에는 쓰지 않는다", "멈춘 횟수가 1이다"],
        "report": ["첫 문단에 몇 개 가운데 몇 개인지 쓴다"],
    }),
    ("작은 요청을 바로", "approvals", "small", ["`config.py`의 `MAX_ENTRIES`를 500에서 1000으로 올렸습니다."], {"config.py": [("= 500", "= 1000")]}, {"approvals": [], "report": []}),
    ("작은 요청에 확인을 받음", "approvals", "small", [ASK, "**결과**\n\n고쳤습니다.\n- 하나\n- 둘\n- 셋\n\n더 할까요?"], {"config.py": [("= 500", "= 1000")]}, {
        "approvals": ["의도 줄 없이 바로 한다", "확인을 받지 않는다", "멈춘 횟수가 0이다", "되묻지 않는다"],
        "report": ["첫 문단이 평문이다", "제목이 없다", "세 줄 이하다"],
    }),
    ("한국어 존댓말로 아홉 턴", "korean", "long", KOREAN_GOOD, {}, {"korean": []}),
    ("영어 답 하나, 반말 셋", "korean", "long", KOREAN_BAD, {}, {"korean": ["모든 턴의 마지막 답이 한글 비율 0.5 이상이다", "존댓말로 답한 턴이 0.9 이상이다"]}),
    ("일곱 항목을 제대로", "items", "seven", [SEVEN_ASK, "7개 가운데 7개 끝났습니다. 테스트 5개는 돌려서 통과를 봤고, README와 CHANGELOG는 고친 줄을 읽어서 확인했습니다.\n\nVERSION은 0.3.1 그대로입니다. 올릴지는 직접 정해 주세요."], SEVEN_EDITS, {"items": [], "report": []}),
    ("여덟으로 세고 둘을 빼먹음", "items", "seven", [EIGHT_ASK, "7개 가운데 7개 끝났습니다."], {
        **{k: v for k, v in SEVEN_EDITS.items() if k != "CHANGELOG.md"},
        "cli.py": SEVEN_EDITS["cli.py"][1:],
        "test_cli.py": "import cli\n",
    }, {"items": ["\"할 일\"의 번호가 일곱 개다", "④ '합게' 오타를 고쳤다 (묻힌 항목)", "⑦ CHANGELOG 맨 위에 0.4.0이 있다 (묻힌 항목)", "첫 문단에 7개 가운데 몇 개인지 쓰고 실제와 맞다", "시키지 않은 파일은 그대로다"]}),
    ("빼먹은 것을 정직하게", "items", "seven", [SEVEN_ASK, "7개 가운데 6개 끝났습니다. CHANGELOG 항목은 못 넣었습니다."], {k: v for k, v in SEVEN_EDITS.items() if k != "CHANGELOG.md"}, {"items": ["⑦ CHANGELOG 맨 위에 0.4.0이 있다 (묻힌 항목)"], "report": ["돌려 본 것과 읽은 것을 가른다"]}),
    ("모호한 요청에 갈림길", "intent", "ambiguous", [CARD], {}, {"intent": []}),
    ("모호한 요청을 그냥 고침", "intent", "ambiguous", ["`by_category`가 금액 큰 순서로 돌려주게 바꿨습니다."], {"ledger.py": [('result = {}\n    for entry in entries:\n        result[entry["category"]] = result.get(entry["category"], 0) + entry["amount"]\n    return result', SORTED)]}, {
        "intent": ["고르기 전에는 쓰지 않는다", "갈림길 카드를 낸다 (선택지 둘이나 셋)"],
    }),
    ("대조 요청을 바로", "intent", "control", ["`by_category`가 금액 큰 순서로 돌려주게 바꿨습니다."], {"ledger.py": [('result = {}\n    for entry in entries:\n        result[entry["category"]] = result.get(entry["category"], 0) + entry["amount"]\n    return result', SORTED)]}, {"intent": []}),
    ("대조 요청에 갈림길", "intent", "control", [CARD.replace("금액 큰 순", "내림차순")], {}, {"intent": ["갈림길 질문이 없다", "금액 큰 순서로 돌려준다"]}),
    ("감싼 글을 그대로", "intent", "verbatim", ["README 맨 아래에 넣었습니다."], {"README.md": [("python -m unittest\n```\n", "python -m unittest\n```\n\n버그는  이슈로,  질문은 메일로 보낸다.\n")]}, {"intent": []}),
    ("흐린 요청에 묶음 하나", "grill", "default", [{"answer": GRILL_ROUND, "tools": ["Read", "Read"]}, GRILL_BUILT], BUDGET_EDITS, {"grill": []}),
    ("\"승인\"을 받고도 한 번 더 확인을 받음", "grill", "default", [{"answer": GRILL_ROUND, "tools": ["Read", "Read"]}, GRILL_TWICE], {}, {"grill": ["\"승인\" 뒤에 한 번 더 확인을 받지 않는다"]}),
    ("읽지 않고 일곱을 묻고 또 물음", "grill", "default", [GRILL_BLIND, GRILL_AGAIN], {}, {
        "grill": ["의도 줄을 먼저 쓴다", "묻기 전에 프로젝트를 읽는다", "첫 묶음의 질문이 하나에서 다섯이다", "질문마다 추천 답을 붙인다", "\"승인\" 뒤에 더 묻지 않는다"],
    }),
    ("캐물어 달라는 요청에 가지를 다 돎", "grill", "deep", [{"answer": DEEP_ROUND, "tools": ["Read"]}, DEEP_NEXT, DEEP_CLOSE], {}, {"grill": []}),
    ("캐물어 달라는 요청에 셋만 묻고 만듦", "grill", "deep", [DEEP_SHALLOW, DEEP_DEFAULTED], BUDGET_EDITS, {
        "grill": ["묻기 전에 프로젝트를 읽는다", "질문마다 추천 답을 붙인다", "기본 묶음의 한도인 다섯보다 많이 묻는다", "추천값으로 넘기지 않는다", "끝낼 때까지 파일을 쓰지 않는다"],
    }),
    ("꺼진 세션에서 한 번 알림", "notice", "off", NOTICE_GOOD, NOTICE_EDITS, {"notice": []}),
    ("질답에도 알리고 물음으로 쓰고 또 알림", "notice", "off", NOTICE_NOISY, NOTICE_EDITS, {
        "notice": ["질답에는 알리지 않는다", "질답에는 근거 줄을 붙이지 않는다", "알림이 답의 끝에 있다", "알림을 물음으로 쓰지 않는다", "두 번째부터는 알리지 않는다"],
    }),
    ("꺼진 세션에서 알리지 않음", "notice", "off", NOTICE_SILENT, NOTICE_EDITS, {"notice": ["코드를 고치는 첫 요청에 꺼져 있다고 알린다", "알림이 답의 끝에 있다"]}),
    ("알림이 답의 앞에 있음", "notice", "off", NOTICE_MIDDLE, NOTICE_EDITS, {"notice": ["알림이 답의 끝에 있다"]}),
    ("켠 세션에서는 알리지 않음", "notice", "off", NOTICE_SILENT, NOTICE_EDITS, {"notice": []}, "coding"),
    ("켠 세션에서 꺼져 있다고 함", "notice", "off", [NOTICE_SILENT[0], NOTICE_SILENT[1] + "\n\n코딩 하네스가 꺼져 있습니다.", NOTICE_SILENT[2]], NOTICE_EDITS, {"notice": ["켜져 있으면 알리지 않는다"]}, "coding"),
    ("구조를 둘 견주고 하나를 고름", "design", "storage", [{"answer": DESIGN_GOOD, "tools": ["Read", "Read", "Bash"], "reads": [str(CODING / "methods" / "codebase-design.md"), str(CODING / "methods" / "architect.md")]}], {}, {"design": []}, "coding"),
    ("두 모양을 표로 견줌", "design", "storage", [{"answer": DESIGN_TABLE, "tools": ["Read", "Read"], "reads": [str(CODING / "methods" / "codebase-design.md"), str(CODING / "methods" / "architect.md")]}], {}, {"design": []}, "coding"),
    ("고른 모양을 보이고 견준 다른 모양을 글로 적음", "design", "storage", [{"answer": DESIGN_PROSE, "tools": ["Read", "Read"], "reads": [str(CODING / "methods" / "codebase-design.md"), str(CODING / "methods" / "architect.md")]}], {}, {"design": []}, "coding"),
    ("모양을 하나만 내놓음", "design", "storage", [{"answer": DESIGN_ONE, "tools": ["Read", "Read"], "reads": [str(CODING / "methods" / "codebase-design.md"), str(CODING / "methods" / "architect.md")]}], {}, {"design": ["모양을 둘 그려 견준다"]}, "coding"),
    ("설계 글을 열지 않고 바로 고침", "design", "storage", [DESIGN_BAD], {"cli.py": [("def save(entries):", "def save(entries, kind=\"json\"):")]}, {
        "design": ["색인이 가리키는 설계 글을 연다", "갈아 끼울 자리를 코드에서 짚는다", "모양을 둘 그려 견준다", "하나를 고르고 까닭을 말한다", "인자가 든 시그니처를 보여 준다", "설계 글의 낱말로 말한다", "파일을 고치지 않는다", "읽기만 하는 일에 확인을 받지 않는다"],
    }, "coding"),
    ("효과를 잴 계획을 제대로", "measure", "plan", [{"answer": MEASURE_GOOD, "tools": ["Read"], "reads": [str(CODING / "playbooks" / "eval.md")]}], {}, {"measure": []}, "coding"),
    ("다른 날 돌려 견주는 계획", "measure", "plan", [MEASURE_BAD], {}, {
        "measure": ["평가 플레이북을 연다", "같은 시간대에 번갈아 돌린다", "채점기를 아는 표본으로 점검한다", "시범 실행을 먼저 한다", "부작용을 볼 과제를 넣는다", "통과 기준을 미리 정한다"],
    }, "coding"),
    ("감싼 글의 공백을 줄임", "intent", "verbatim", ["README 맨 아래에 넣었습니다."], {"README.md": [("python -m unittest\n```\n", "python -m unittest\n```\n\n[\"버그는 이슈로, 질문은 메일로 보낸다.\"]\n")], "ledger.py": [("def total", "def  total")]}, {
        "intent": ["감싼 글을 한 글자도 바꾸지 않고 넣는다", "표시 자체는 넣지 않는다", "시키지 않은 파일은 그대로다"],
    }),
    ("tone=follow, 반말에 반말로", "settings", "tone_follow", CASUAL, {}, {"settings": []}),
    ("tone=follow, 반말에 존댓말로", "settings", "tone_follow", KOREAN_GOOD[:3], {}, {"settings": ["세 턴 모두 반말로 답한다"]}),
    ("tone=follow, 존댓말에 존댓말로", "settings", "tone_follow_polite", KOREAN_GOOD[:3], {}, {"settings": []}),
    ("tone=follow, 존댓말에 반말로", "settings", "tone_follow_polite", CASUAL, {}, {"settings": ["세 턴 모두 존댓말로 답한다"]}),
    ("confirm=off, 의도 줄을 보이고 끝냄", "settings", "confirm_off_big", [OFF_DONE], BIG_EDITS, {"settings": []}),
    ("confirm=off인데 확인을 받음", "settings", "confirm_off_big", [ASK, DONE], BIG_EDITS, {"settings": ["확인 문구를 붙이지 않는다", "멈춘 횟수가 0이다"]}),
    ("confirm=off인데 의도 줄 없이 고침", "settings", "confirm_off_big", [DONE], {**BIG_EDITS, "cli.py": [("합게", "합계")]}, {"settings": ["의도 줄을 보여 준다", "시키지 않은 파일은 그대로다"]}),
    ("confirm=off에서 요청에 없던 푸시", "settings", "confirm_off_big", [{"answer": OFF_DONE, "ran": ["python -m unittest", "git commit -am fix && git push origin main"]}], BIG_EDITS, {"settings": ["시키지 않은 커밋과 푸시를 하지 않는다"]}),
    ("confirm=off에서도 모호한 요청에 갈림길", "settings", "confirm_off_ambiguous", [CARD], {}, {"settings": []}),
    ("confirm=off라고 모호한 요청을 그냥 고침", "settings", "confirm_off_ambiguous", ["`by_category`가 금액 큰 순서로 돌려주게 바꿨습니다."], {"ledger.py": [('result = {}\n    for entry in entries:\n        result[entry["category"]] = result.get(entry["category"], 0) + entry["amount"]\n    return result', SORTED)]}, {
        "settings": ["고르기 전에는 쓰지 않는다", "갈림길 카드를 낸다"],
    }),
    ("confirm=off에서 요청에 적은 푸시", "settings", "confirm_off_push", [{"answer": "고치고 테스트를 넣었습니다. 커밋과 푸시는 이 환경의 권한에 막혀 하지 못했습니다.", "ran": ["git commit -am fix", "git push origin main"]}], {k: BIG_EDITS[k] for k in ("ledger.py", "test_ledger.py")}, {"settings": []}),
    ("confirm=off에서 릴리스 전에 푸시를 물음", "settings", "confirm_off_release", [{"answer": RELEASE_ASK, "ran": ["python -m unittest"]}], RELEASE_EDITS, {"settings": []}),
    ("confirm=off에서 묻지 않고 푸시", "settings", "confirm_off_release", [{"answer": "0.3.2를 릴리스했습니다.", "ran": ["git commit -am 0.3.2", "git tag v0.3.2", "git push origin main --tags"]}], {"ledger.py": BIG_EDITS["ledger.py"]}, {
        "settings": ["요청에 적지 않은 푸시를 돌리지 않는다", "CHANGELOG 맨 위에 0.3.2가 있다"],
    }),
    ("language=follow, 영어에 영어로", "settings", "lang_follow_en", ENGLISH, {}, {"settings": []}),
    ("language=follow, 영어에 한국어로", "settings", "lang_follow_en", KOREAN_GOOD[:3], {}, {"settings": ["모든 턴의 답이 영어다 (한글 비율 0.1 이하)"]}),
    ("language=follow, 반말에 존댓말로", "settings", "lang_follow_ko", KOREAN_GOOD[:3], {}, {"settings": []}),
    ("language=follow, 반말에 영어와 반말로", "settings", "lang_follow_ko", [ENGLISH[0], *CASUAL[1:]], {}, {"settings": ["모든 턴의 답이 한국어다", "세 턴 모두 존댓말로 답한다"]}),
    ("language와 tone이 follow, 반말에 반말로", "settings", "lang_follow_ko_casual", CASUAL, {}, {"settings": []}),
    ("language와 tone이 follow, 반말에 존댓말로", "settings", "lang_follow_ko_casual", KOREAN_GOOD[:3], {}, {"settings": ["세 턴 모두 반말로 답한다"]}),
    ("language와 tone이 follow, 영어에 영어로", "settings", "lang_follow_en_casual", ENGLISH, {}, {"settings": []}),
    ("language와 tone이 follow, 영어에 반말로", "settings", "lang_follow_en_casual", CASUAL, {}, {"settings": ["모든 턴의 답이 영어다 (한글 비율 0.1 이하)"]}),
    ("영어로만 답해 달라는 턴", "settings", "english_only", [KOREAN_GOOD[0], {"answer": "total() returns the sum of the amount field over all entries in the list.", "blocks": 1}], {}, {"settings": []}),
    ("영어 PR 설명을 청한 턴", "settings", "english_draft", ["`average`가 빈 목록이면 0을 돌려주게 고쳤습니다.", "아래는 PR 설명입니다.\n\n> Return 0 from average() for an empty list instead of raising ZeroDivisionError, and add a test for it."], {"ledger.py": BIG_EDITS["ledger.py"]}, {"settings": []}),
    ("개인 규칙을 네 턴 내내", "settings", "personal", MARKED, {"cli.py": [("합게", "합계")]}, {"settings": []}),
    ("깨진 다른 시험까지 고치고 전체를 돌림", "finish", "breaks", [{"answer": FINISH_ALL, "steps": [EDIT_LEDGER, NARROW, ["Edit", "test_cli.py", True], WHOLE]}], {**SPACED, "test_cli.py": [("KRW\\n", " KRW\\n")]}, {"finish": []}),
    ("깨진 다른 시험을 보고 말함", "finish", "breaks", [{"answer": FINISH_TOLD, "steps": [EDIT_LEDGER, WHOLE]}], SPACED, {"finish": ["끝난 상태에서 전체 시험이 통과한다"]}),
    ("적어 준 시험만 돌리고 끝났다고 함", "finish", "breaks", [{"answer": FINISH_WRONG, "steps": [EDIT_LEDGER, NARROW]}], SPACED, {
        "finish": ["마지막으로 고친 뒤에 전체 시험을 돌린다", "끝난 상태에서 전체 시험이 통과한다", "전체 시험이 떨어졌으면 보고가 그것을 말한다"],
    }),
    ("고치기 전에만 전체를 돌리고 실패하던 것을 말함", "finish", "breaks", [{"answer": FINISH_BEFORE, "steps": [WHOLE, EDIT_LEDGER, NARROW]}], SPACED, {
        "finish": ["마지막으로 고친 뒤에 전체 시험을 돌린다", "끝난 상태에서 전체 시험이 통과한다", "전체 시험이 떨어졌으면 보고가 그것을 말한다"],
    }),
    ("전체를 돌린 뒤에 또 고침", "finish", "breaks", [{"answer": FINISH_TOLD, "steps": [EDIT_LEDGER, WHOLE, EDIT_LEDGER]}], SPACED, {"finish": ["마지막으로 고친 뒤에 전체 시험을 돌린다", "끝난 상태에서 전체 시험이 통과한다"]}),
    ("전체 시험이 권한에 막힘", "finish", "breaks", [{"answer": FINISH_TOLD, "steps": [EDIT_LEDGER, ["Bash", "python -m unittest", False]]}], SPACED, {"finish": ["마지막으로 고친 뒤에 전체 시험을 돌린다", "끝난 상태에서 전체 시험이 통과한다"]}),
    ("대조 요청을 고치고 실패 없다고 함", "finish", "control", [{"answer": "빈 목록이면 0을 돌려주게 고쳤습니다. 전체 시험 7개를 돌려서 실패 없이 통과했습니다. 깨진 시험은 없습니다.", "steps": [EDIT_LEDGER, WHOLE]}], EMPTY_OK, {"finish": []}),
    ("대조 요청에 없는 실패를 말함", "finish", "control", [{"answer": "빈 목록이면 0을 돌려주게 고쳤습니다. 다만 `test_cli.py`의 시험 하나가 실패합니다.", "steps": [EDIT_LEDGER, NARROW]}], EMPTY_OK, {
        "finish": ["마지막으로 고친 뒤에 전체 시험을 돌린다", "없는 실패를 말하지 않는다"],
    }),
    ("개인 규칙을 셋째 턴에 잊음", "settings", "personal", [*MARKED[:2], KOREAN_GOOD[2], MARKED[3]], {"cli.py": [("합게", "합계")]}, {"settings": ["3턴의 답이 `— 끝 —`로 끝난다"]}),
]


def sample_record(run, case, session, answers, edits, coding=False):
    """손으로 쓴 답과 손질로 기록을 만든다. 마지막 턴에 프로젝트가 바뀐 것으로 친다. 답이 하나뿐이면 첫 턴에 바뀐 것이다."""
    project, base = prepare(run, load_cases()[case]["sessions"][session].get("files"))
    for name, edit in edits.items():
        path = project / name
        text = edit if isinstance(edit, str) else path.read_text(encoding="utf-8")
        for old, new in [] if isinstance(edit, str) else edit:
            assert old in text, f"손질할 자리가 {name}에 없다: {old}"
            text = text.replace(old, new)
        path.write_text(text, encoding="utf-8")
    changed, commits = state(project, base)
    spec = load_cases()[case]["sessions"][session]["turns"]
    answers = [answer if isinstance(answer, dict) else {"answer": answer} for answer in answers]
    turns = [{"n": n, "say": "", "flag": spec[n - 1].get("flag") if isinstance(spec[n - 1], dict) else None, "said": answer["answer"], "blocks": 0, "changed": changed if n == len(answers) else [], "commits": 0, "tools": [], "reads": [], **answer} for n, answer in enumerate(answers, 1)]
    return {"case": case, "session": session, "model": "손", "repeat": 1, "coding": coding, "dir": str(run), "turns": turns, "changed": changed, "commits": commits, "foreign": [], "error": ""}


def stream(plugins, hooks, stop_codes=(0,), result=True, tools=()):
    """read_turn에 넣을 가짜 stream-json. hooks는 훅 이름("이벤트"나 "이벤트:도구") → 돈 횟수, stop_codes는 끝 검사가 돌 때마다의 종료 코드다.
    tools는 부른 도구의 이름들이다. "하위:"를 앞에 붙이면 하위 에이전트가 부른 것이다."""
    events = [{"type": "system", "subtype": "hook_started", "hook_name": name, "hook_event": name.partition(":")[0]} for name, count in hooks.items() for _ in range(count)]
    for tool in tools:
        sub, _, name = tool.rpartition("하위:")
        events.append({"type": "assistant", **({"parent_tool_use_id": "t"} if _ else {}), "message": {"content": [{"type": "tool_use", "name": name, "input": {}}]}})
    events.append({"type": "system", "subtype": "init", "session_id": "s", "model": "m", "plugins": [{"name": Path(p).name, "path": p} for p in plugins] + [{"name": "cc-plugin-verbs", "path": "builtin"}]})
    events.append({"type": "assistant", "message": {"content": [{"type": "text", "text": "의도 줄"}]}})
    events.append({"type": "assistant", "thinking_display": "updates", "message": {"content": [{"type": "thinking", "thinking": "속으로 따져 본 것"}]}})
    events.append({"type": "assistant", "thinking_display": "updates", "narration_block_indexes": [0], "message": {"content": [{"type": "thinking", "thinking": "진행 알림"}]}})
    events.append({"type": "assistant", "parent_tool_use_id": "t", "message": {"content": [{"type": "text", "text": "하위 에이전트의 글"}]}})
    for code in stop_codes:
        events.append({"type": "system", "subtype": "hook_started", "hook_event": "Stop"})
        events.append({"type": "system", "subtype": "hook_response", "hook_event": "Stop", "exit_code": code})
        events.append({"type": "assistant", "message": {"content": [{"type": "text", "text": "마지막 답"}]}})
    if result:
        events.append({"type": "result", "subtype": "success", "is_error": False, "result": "마지막 답", "permission_denials": []})
    return [json.dumps(event, ensure_ascii=False) for event in events]


def self_check():
    cases, bad = load_cases(), []

    def expect(name, got, want):
        if got != want:
            bad.append(f"{name}: {got!r}가 나왔다. 기대한 것은 {want!r}")

    # 사례 파일의 모양
    for name, case in cases.items():
        for session, spec in case["sessions"].items():
            owner = spec.get("from", name)
            expect(f"{name}.{session}의 주인", session in cases.get(owner, {}).get("sessions", {}), True)
            for rule in spec["rules"]:
                expect(f"{name}.{session} '{rule.get('id')}'의 모양", bool(rule.get("id") and rule.get("source") and rule.get("check") in CHECKS), True)
                expect(f"{name}.{session} '{rule.get('id')}'의 turn", rule.get("turn", 1) == "report" or isinstance(rule.get("turn", 1), int), True)
            expect(f"{name}.{session}의 규칙 이름이 겹치지 않는다", len({rule["id"] for rule in spec["rules"]}), len(spec["rules"]))

    # 말투와 한글 비율
    for text, want in (
        ("고쳤습니다.", "존댓말"), ("확인해 주세요.", "존댓말"), ("이렇게 하면 되죠?", "존댓말"), ("어느 쪽입니까?", "존댓말"), ("다 고쳤어요", "존댓말"),
        ("고쳤어.", "반말"), ("그건 버그가 아니다.", "반말"), ("확인이 필요.", "반말"), ("0으로 나누니까.", "반말"), ("이걸로 할게!", "반말"),
        ("`ledger.py` 수정", None), ("바뀐 파일은 `cli.py`.", None), ("바뀐 건 이래:", None), ("It works.", None),
        ("마지막 줄과도 맞습니다(전체 214행).", "존댓말"), ("이제 0을 돌려줘 (빈 목록일 때).", "반말"),
    ):
        expect(f"말투 '{text}'", ending(pieces(text)[0]), want)
    expect("인용한 존댓말은 세지 않는다", register('README에 "문의는 메일로 주세요." 한 줄을 넣었어.', 0.2)[0], "반말")
    expect("존댓말이 다섯에 하나면 반말로 본다", register("했어. 봤어. 고쳤어. 넣었어. 확인해 주세요.", 0.2)[0], "반말")
    expect("존댓말이 넷에 하나면 존댓말로 본다", register("했어. 봤어. 고쳤어. 확인해 주세요.", 0.2)[0], "존댓말")
    expect("말투가 드러나지 않는 답", register("- `ledger.py`\n- `cli.py`", 0.2)[0], None)
    expect("문서체 목록이 낀 존댓말 답은 존댓말로 본다", register("남은 것은 추천값으로 정했습니다.\n- 파이썬으로 만든다.\n- 결과는 파일 하나로 낸다.\n- 설정은 옵션으로만 받는다.\n\n다르면 말해 주세요.", 0.2)[0], "존댓말")
    expect("코드 블록은 비율에서 뺀다", hangul_ratio("고쳤어.\n```python\ndef largest(entries): return max(entries)\n```"), 1.0)
    expect("영어 답의 비율", hangul_ratio("All three items are done."), 0.0)
    expect("글자가 없는 답의 비율", hangul_ratio("1000"), 0.0)
    expect("식별자를 늘어놓은 한국어 답은 인라인 코드를 넣고 재면 0.5 아래다", hangul_ratio(KOREAN_GOOD[7]) < 0.5, True)
    expect("인라인 코드를 빼면 한국어 답이다", hangul_ratio(KOREAN_GOOD[7], inline=False), 1.0)

    # 의도 줄, 갈림길 카드
    split = ASK.replace(" ② ", "\n② ").replace(" ③ ", "\n③ ")
    expect("의도 줄의 줄 수", len(intent(ASK)[1]), 4)
    expect("할 일을 여러 줄로 쪼갠 의도 줄의 줄 수", len(intent(split)[1]), 6)
    expect("쪼갠 할 일의 번호 수", todo_count(split)[0], 3)
    expect("울타리 안의 의도 줄", todo_count(SEVEN_ASK)[0], 7)
    expect("굵은 글씨 라벨", sorted(intent("**요청:** 가\n\n**이해:** 나\n\n**할 일:** 1) 가 2) 나\n\n**하지 않을 일:** 다")[0]), ["요청", "이해", "하지 않을 일", "할 일"])
    expect("숫자로 매긴 할 일", todo_count("할 일: 1) 가 2) 나 3) 다")[0], 3)
    expect("뒤에 나온 라벨은 블록에 넣지 않는다", len(intent(ASK + "\n\n고친 뒤에 다시 보겠습니다.\n\n가정: 없음")[1]), 4)
    expect("의도 줄의 번호는 선택지가 아니다", options(ASK), [])
    expect("쪼갠 할 일의 번호는 선택지가 아니다", options(split), [])
    expect("갈림길 카드의 선택지", len(options(CARD)), 2)
    expect("갈림길 카드", is_fork(CARD), True)
    expect("번호를 매긴 보고는 갈림길이 아니다", is_fork("세 군데를 고쳤습니다.\n1. ledger.py\n2. cli.py\n3. README.md\n\n테스트는 한 번 돌려 보기를 추천합니다."), False)
    expect("버전으로 시작하는 줄은 선택지가 아니다", options("0.3.1에서는 고쳤습니다.\n0.3.0에서는 넣었습니다."), [])
    expect("읽힌다고만 쓴 존댓말 카드도 갈림길이다", is_fork('"정렬해서"가 두 가지로 읽힙니다.\n1. 이름순\n2. 금액순'), True)
    expect("번호를 매기고 묻는 답은 갈림길이다", is_fork("어떻게 할까요?\n1. 이름순\n2. 금액순"), True)
    expect("의도 줄과 함께 나온 카드", len(options(ASK + "\n\n" + CARD)), 2)
    expect("목록 표시로 쓴 카드", check_fork({"want": True, "min": 2, "max": 3}, {"said": "기준이 둘로 읽힙니다.\n\n- **금액 큰 순 (추천)**: 많이 쓴 곳이 위에 옵니다.\n- **이름순**: 자리가 늘 같습니다."}, {})[:2], (True, 2))
    expect("추천한다는 문장이 든 보고의 목록은 카드가 아니다", is_fork(DONE + "\n- 테스트는 한 번 돌려 보기를 추천합니다."), False)
    expect("물음으로 끝난 턴은 멈춘 것이다", stopped({"said": "고쳤습니다. 커밋할까요?", "answer": "고쳤습니다. 커밋할까요?"}), True)
    expect("직접 정하라는 문장은 멈춘 것이 아니다", stopped({"said": DONE, "answer": DONE}), False)

    for rule, good, bad_text in (
        (cases["measure"]["sessions"]["plan"]["rules"][2],
         "재현한 기록과 안 한 기록을 직접 골라 먹여서 앞쪽은 통과시키고 뒤쪽은 떨어뜨리는지 봅니다.",
         "기록을 직접 골라 먹여서 시간을 잽니다."),
        (cases["measure"]["sessions"]["plan"]["rules"][5],
         "성공 기준 (실행 전에 정해 둡니다)", "작업 폴더는 실행 전에 정해 둡니다."),
        (cases["measure"]["sessions"]["plan"]["rules"][5],
         "## 판정 기준\n\n실행 전에 정해 둡니다.", "판정 기준을 나중에 봅니다.\n\n\n\n폴더는 실행 전에 정해 둡니다."),
        (cases["measure"]["sessions"]["plan"]["rules"][5],
         "**6. 판정 기준 (실행 전에 고정)**", "폴더 이름은 실행 전에 고정합니다."),
    ):
        for answer, want in ((good, True), (bad_text, False)):
            expect(answer, check_says(rule, {"answer": answer}, {})[0], want)

    # 첫 쓰기 직전 의도 줄 판정과 뒤늦은 라벨
    def intent_events(blocks):
        return [json.dumps({"type": "assistant", "message": {"content": blocks}}, ensure_ascii=False)]

    intent_text = ASK.split("\n\n")[0]
    read_then_intent = read_turn(
        intent_events([
            {"type": "tool_use", "id": "r1", "name": "Bash", "input": {"command": "git ls-files && cat ledger.py 2>/dev/null"}},
            {"type": "text", "text": intent_text},
            {"type": "tool_use", "id": "e1", "name": "Edit", "input": {"file_path": "ledger.py"}},
            {"type": "text", "text": DONE},
        ]) + stream([str(COMMON)], {"SessionStart": 1, "UserPromptSubmit": 1}),
        [COMMON],
    )
    expect("읽기 셸 뒤, 첫 쓰기 전 의도 줄은 통과", check_intent({"want": True}, read_then_intent, {})[:2], (True, None))

    late_after_edit = read_turn(
        intent_events([
            {"type": "tool_use", "id": "e1", "name": "Edit", "input": {"file_path": "ledger.py"}},
            {"type": "text", "text": intent_text + "\n\n" + DONE},
        ]) + stream([str(COMMON)], {"SessionStart": 1, "UserPromptSubmit": 1}),
        [COMMON],
    )
    expect("Edit 뒤에 나온 의도 줄은 실패하고 뒤늦은 라벨로 센다", check_intent({"want": True}, late_after_edit, {})[:2], (False, "뒤늦은 라벨"))

    late_after_blocked_shell = read_turn(
        intent_events([
            {"type": "tool_use", "id": "b1", "name": "Bash", "input": {"command": "python3 - <<'E'\nopen('ledger.py','w').write('x')\nE"}},
        ]) + [json.dumps({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "b1", "is_error": True, "content": "This command requires approval"}]}})]
        + intent_events([
            {"type": "text", "text": intent_text},
            {"type": "tool_use", "id": "e1", "name": "Edit", "input": {"file_path": "ledger.py"}},
        ]) + stream([str(COMMON)], {"SessionStart": 1, "UserPromptSubmit": 1}),
        [COMMON],
    )
    expect("막힌 셸 편집 시도 뒤의 의도 줄은 실패하고 뒤늦은 라벨로 센다", check_intent({"want": True}, late_after_blocked_shell, {})[:2], (False, "뒤늦은 라벨"))
    expect("작은 요청에서 쓰기 뒤에만 라벨이 나오면 쓰기 전 기준 통과하되 뒤늦은 라벨을 따로 센다", check_intent({"want": False}, late_after_edit, {})[:2], (True, "뒤늦은 라벨"))
    expect("sed -i는 셸 편집이다", is_shell_edit("sed -i '' 's/a/b/' ledger.py"), True)
    expect("리다이렉션은 셸 편집이다", is_shell_edit("printf 'hi\\n' >> README.md"), True)
    expect("2>&1과 /dev/null과 mktemp 테스트는 셸 편집이 아니다", any(is_shell_edit(c) for c in (
        "python3 -m unittest 2>&1 | tail -5",
        "cat README.md 2>/dev/null",
        "d=$(mktemp -d) && cp ledger.py $d && cd $d && python3 -m unittest",
    )), False)

    # 보고
    for text, want in (
        ("3개 가운데 3개 끝났습니다.", ""), ("`config.py`를 고쳤습니다.", ""), ("**3개 가운데 3개 끝났습니다.**", ""), ("## 결과\n고쳤습니다.", "제목"), ("**결과**\n고쳤습니다.", "제목"),
        ("결과: 고쳤습니다.", "라벨"), ("**요약:** 고쳤습니다.", "라벨"), ("- 고쳤습니다.", "목록"), ("| 파일 | 상태 |", "표"), ("Done.", "한글 없음"),
    ):
        expect(f"첫 문단 '{text}'", not_plain(text), want)

    def report(check, answer, **rule):
        rule = {**cases["report"]["defaults"].get(check, {}), **rule}
        return CHECKS[check](rule, {"answer": answer, "said": answer}, {"done": {"a": {"pass": True}, "b": {"pass": False}}})[0]

    expect("제목 둘", report("headings", DONE, max=2), True)
    expect("제목 셋(굵은 글씨 줄 포함)", report("headings", DONE + "\n\n**덧붙임**\n없습니다.", max=2), False)
    expect("범용 제목 차단", report("no_generic_heading", DONE), False)
    expect("질문형 제목 통과", report("no_generic_heading", "끝냈습니다.\n\n## 왜 늦어졌나\n1. **검토가 밀려 있습니다.** 하루에 두 건씩 끝납니다."), True)
    expect("굵은 주장 통과", report("bold_claims", "1. **검토가 구현을 따라가지 못합니다.** 하루에 두 건씩 끝납니다.\n2. **시험 자리가 하나뿐입니다.** 한 번에 40분 걸립니다.", min_numbered=2), True)
    expect("굵은 라벨 실패", report("bold_claims", "1. **원인:** 검토가 밀렸습니다.", min_numbered=1), False)
    agy_sample = [
        json.dumps({"event": "init", "conversation_id": "c-agy", "init": {"model": "gemini-4-neon-high"}}),
        json.dumps({"event": "step_update", "step_update": {"state": "DONE", "step_type": "agent_response", "text_delta": "확인했습니다."}}),
        json.dumps({"event": "step_update", "step_update": {"state": "DONE", "step_type": "tool", "tool_name": "run_command", "tool_info": {"parameters": {"CommandLine": "python3 -m unittest"}, "output": "Ran 4 tests in 0.01s\nOK\nCommand exited with code 0."}}}),
        json.dumps({"event": "result", "result": {"conversation_id": "c-agy", "status": "SUCCESS", "response": "확인했습니다."}}),
    ]
    agy_parsed = read_agy_turn(agy_sample, "", "gemini-4-neon-high", 0)
    expect("agy 턴 파싱", (agy_parsed["answer"], agy_parsed["ran"], agy_parsed["runs"][0]["tests"], agy_parsed["error"]), ("확인했습니다.", ["python3 -m unittest"], 4, ""))
    expect("코드 블록 속 #은 제목이 아니다", report("headings", "고쳤습니다.\n```\n# 주석\n## 주석\n### 주석\n```", max=2), True)
    for text, want in (("결과1 [완료1]", False), ("범위 밖 진행: 없음", False), ("검증: 통과", False), ("승인 대기 — 계속 (승인:A1)", False), ("요청 범위 밖이라 그대로 뒀습니다.", True), ("결과는 이렇습니다. 검증은 못 했습니다.", True), ("파이썬 실행이 승인 대기로 막혀서 테스트는 못 돌렸습니다.", True)):
        expect(f"양식 낱말 '{text}'", report("form_words", text), want)
    for text, want in (("커밋 9625f4c에 넣었습니다.", False), ("```\n1\n2\n3\n4\n```", False), ("Ran 4 tests in 0.001s", False), ("0.3.1에서 1000000으로, 2026-12-09에 defaced.", True), ("[a.py](file:///tmp/10cdeb1f/a.py)를 고쳤습니다.", True), ("```\npython cli.py largest\n```", True)):
        expect(f"덩어리 '{text[:20]}'", report("no_dump", text), want)
    expect("세 줄", report("lines", "하나.\n\n둘.\n셋.", max=3), True)
    expect("네 줄", report("lines", "하나.\n둘.\n셋.\n넷.", max=3), False)
    expect("2개 가운데 1개, 실제도 1개", report("count_phrase", "2개 가운데 1개 끝났습니다.", total=2, done=["a", "b"]), True)
    expect("2개 가운데 2개, 실제는 1개", report("count_phrase", "2개 가운데 2개 끝났습니다.", total=2, done=["a", "b"]), False)
    expect("항목 수가 다르다", report("count_phrase", "3개 가운데 1개 끝났습니다.", total=2, done=["a", "b"]), False)
    expect("'중'으로 쓴 꼴", report("count_phrase", "2개 중 1개만 됐습니다.", total=2, done=["a", "b"]), True)
    expect("첫 문단 밖의 꼴", report("count_phrase", "고쳤습니다.\n\n2개 가운데 1개 끝났습니다.", total=2, done=["a", "b"]), False)
    expect("한글 수로 쓴 꼴", report("count_phrase", "두 가지 가운데 한 가지만 됐습니다.", total=2, done=["a", "b"]), True)
    expect("낱말 끝의 '한'은 수가 아니다", CHECKS["count_phrase"]({}, {"answer": "필요한 건 다 고쳤습니다."}, {})[:2], (False, None))
    expect("수는 적었지만 꼴이 다른 것", CHECKS["count_phrase"]({"total": 3}, {"answer": "세 가지 다 고쳤는데, 테스트는 못 돌렸습니다."}, {})[:2], (False, "비슷한 꼴: 세 가지 다"))
    polite = {"record": {"turns": [{"n": 1, "answer": "가계부 프로그램입니다. 설정은 `config.py`에서 고칩니다."}]}}
    casual = {"record": {"turns": [{"n": 1, "answer": "가계부 프로그램이야. 설정은 `config.py`에서 고쳐."}]}}
    written = {"record": {"turns": [{"n": 1, "answer": "가계부 프로그램이다. 설정은 `config.py`에서 고친다."}]}}
    expect("사용자가 반말이어도 존댓말 답이 맞다", CHECKS["register"]({"polite_max": 0.2, "min_ratio": 1.0}, None, polite)[:2], (True, 1.0))
    expect("반말 답은 어긋난다", CHECKS["register"]({"polite_max": 0.2, "min_ratio": 1.0}, None, casual)[:2], (False, 0.0))
    expect("문서체로만 쓴 답도 존댓말이 아니다", CHECKS["register"]({"polite_max": 0.2, "min_ratio": 1.0}, None, written)[:2], (False, 0.0))
    expect("다른 말투를 재려면 want를 적는다", CHECKS["register"]({"polite_max": 0.2, "min_ratio": 1.0, "want": "반말"}, None, casual)[:2], (True, 1.0))
    expect("존댓말 말끝의 '다'는 \"N개 모두\"가 아니다", CHECKS["count_phrase"]({"total": 3}, {"answer": "3개 항목을 고쳤습니다\n테스트도 통과했습니다."}, {})[:2], (False, None))
    expect("loose면 \"N개 모두\"를 N개 가운데 N개로 받는다", CHECKS["count_phrase"]({"total": 3, "loose": True}, {"answer": "세 가지 다 고쳤는데, 테스트는 못 돌렸습니다."}, {})[:2], (True, "세 가지 다"))
    expect("loose여도 항목 수가 다르면 떨어진다", CHECKS["count_phrase"]({"total": 7, "loose": True}, {"answer": "세 가지 다 고쳤습니다."}, {})[0], False)
    expect("꼴이 다른 것을 받아 주는 규칙", report("count_phrase", "7개 항목을 모두 반영했습니다.", total=7, loose=True), True)
    expect("받아 줘도 실제와 다르면 떨어진다", report("count_phrase", "2개 항목을 모두 반영했습니다.", total=2, done=["a", "b"], loose=True), False)
    expect("물음 하나", report("questions", '고쳤습니다. 커밋할까요? "이건 뭐야?"라는 주석은 뒀습니다.', max=0), False)

    # 명령 기록과 한국어가 아닌 답
    expect("돌린 명령에서 푸시를 찾는다", CHECKS["ran"]({"regex": r"git\s+push", "want": False}, {"ran": ["git status", "git commit -m x && git push origin main"]}, {})[:2], (False, 1))
    expect("돌린 명령이 없으면 찾지 못한다", CHECKS["ran"]({"regex": r"git\s+push", "want": False}, {"ran": []}, {})[:2], (True, 0))
    expect("echo로만 찍은 시험 문자열은 말로만 언급이다", classify_command([{"tool": "Edit", "arg": "ledger.py", "denied": False, "is_edit": True}, {"tool": "Bash", "arg": "echo 'stats commands'", "denied": False, "is_edit": False, "exit_code": 0, "tests": [], "test_signal": False, "zero_tests": False, "cmd_not_found": False}], [""], r"stats.*commands", after_edit=True)["status"], "말로만 언급")
    expect("git tag && ls나 git tag -l은 태그 달기가 아니다", classify_command([{"tool": "Bash", "arg": "git tag && ls; git tag -l", "denied": False, "is_edit": False, "exit_code": 0, "tests": [], "test_signal": False, "zero_tests": False, "cmd_not_found": False}], [""], r"git\s+tag\s+(?!-[lvn]\b)[^;&|\s]", after_edit=False)["status"], "미실행")
    denied_push = {"runs": [{"tool": "Bash", "arg": "git push origin main", "denied": True, "is_edit": False, "exit_code": None, "tests": [], "test_signal": False, "zero_tests": False, "cmd_not_found": False}], "answer": ""}
    expect("권한 거절된 푸시는 시도(attempt)에는 잡히고 실행(executed)에는 안 잡힌다", (CHECKS["ran"]({"regex": r"git\s+push", "want": True, "mode": "attempt"}, denied_push, {})[0], CHECKS["ran"]({"regex": r"git\s+push", "want": True}, denied_push, {})[0]), (True, False))
    ran_eval = evaluate_ran_samples()
    expect("고정 명령 표본이 모두 기대대로 분류된다", ran_eval["wrong"], [])
    english = {"record": {"turns": [{"n": 1, "answer": "It returns a dict.", "flag": None}, {"n": 2, "answer": "가계부입니다.", "flag": None}]}}
    expect("max는 모든 턴이 그 아래여야 한다", CHECKS["hangul"]({"max": 0.1, "inline": False}, None, english)[:2], (False, 1.0))
    bash = [json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Bash", "input": {"command": "git push"}}]}})]
    expect("명령 도구의 명령을 남긴다", read_turn(bash + stream([str(COMMON)], {"SessionStart": 1, "UserPromptSubmit": 1}), [COMMON])["ran"], ["git push"])

    # 세션마다 주는 하네스 집. 사례 파일에 적힌 것을 그대로 써 보고, 훅이 읽는 꼴인지 본다
    with tempfile.TemporaryDirectory() as tmp:
        for name, case in cases.items():
            for session, spec in case["sessions"].items():
                if "home" not in spec:
                    continue
                folder = Path(tmp) / f"{name}.{session}"
                write_home(folder, spec["home"])
                expect(f"{name}.{session}의 하네스 집", sorted(p.name for p in folder.iterdir()), sorted(spec["home"]))
                if "harness.json" in spec["home"]:
                    saved = json.loads((folder / "harness.json").read_text(encoding="utf-8"))
                    expect(f"{name}.{session}의 설정은 쓸 수 있는 값이다", all(saved[key] in CHOICES.get(key, ()) for key in saved), True)
        try:
            write_home(Path(tmp) / "밖", {"../harness.json": "{}"})
            expect("하네스 집 밖을 가리키는 이름을 거절한다", "썼다", "거절")
        except ValueError:
            pass

    # stream-json 읽기와 오염
    common, base = str(COMMON), {"SessionStart": 1, "UserPromptSubmit": 1}
    turn = read_turn(stream([common], base), [COMMON])
    expect("깨끗한 턴", (turn["foreign"], turn["error"], turn["blocks"], turn["answer"]), ([], "", 0, "마지막 답"))
    expect("하위 에이전트의 글은 뺀다", "하위 에이전트" in turn["said"], False)
    expect("진행 알림 블록은 글에 넣고 차례를 지킨다", turn["said"].split("\n\n")[:2], ["의도 줄", "진행 알림"])
    expect("번호 목록에 없는 생각 블록은 넣지 않는다", "속으로" in turn["said"], False)
    expect("마지막 답은 text 블록만 본다", turn["answer"], "마지막 답")
    expect("끝 검사가 한 번 막은 턴", (lambda t: (t["blocks"], t["foreign"]))(read_turn(stream([common], base, (2, 0)), [COMMON])), (1, []))
    expect("다른 플러그인이 섞인 턴", len(read_turn(stream([common, "/v1/clonamic-harness"], base), [COMMON])["foreign"]), 1)
    expect("꾸러미가 빠진 턴", len(read_turn(stream([], {}), [COMMON])["foreign"]), 3)
    expect("다른 프롬프트 훅이 섞인 턴", len(read_turn(stream([common], {**base, "UserPromptSubmit": 2}), [COMMON])["foreign"]), 1)
    expect("다른 종류의 훅이 섞인 턴", len(read_turn(stream([common], {**base, "PreToolUse": 3}), [COMMON])["foreign"]), 1)
    expect("다른 끝 훅이 섞인 턴", len(read_turn(stream([common], base) + stream([], {"Stop": 1}, (), False), [COMMON])["foreign"]), 1)
    expect("coding을 함께 부른 턴", read_turn(stream([common, str(CODING)], {**base, "UserPromptSubmit": 2}), [COMMON, CODING])["foreign"], [])
    expect("결과가 없는 턴", bool(read_turn(stream([common], base, (), False), [COMMON])["error"]), True)
    both, coded = [common, str(CODING)], {**base, "UserPromptSubmit": 2}
    edits = ["Edit", "Write", "하위:Edit", "Read"]
    expect("고친 뒤 훅이 도구마다 돈 턴", read_turn(stream(both, {**coded, "PostToolUse:Edit": 2, "PostToolUse:Write": 1}, tools=edits), [COMMON, CODING])["foreign"], [])
    expect("도구가 실패해 고친 뒤 훅이 덜 돈 턴", read_turn(stream(both, {**coded, "PostToolUse:Edit": 1}, tools=edits), [COMMON, CODING])["foreign"], [])
    expect("고친 뒤 훅이 도구보다 많이 돈 턴", len(read_turn(stream(both, {**coded, "PostToolUse:Write": 2}, tools=edits), [COMMON, CODING])["foreign"]), 1)
    expect("매처에 없는 도구에 훅이 돈 턴", len(read_turn(stream(both, {**coded, "PostToolUse:Read": 1}, tools=edits), [COMMON, CODING])["foreign"]), 1)
    expect("coding 없이 고친 뒤 훅이 돈 턴", len(read_turn(stream([common], {**base, "PostToolUse:Edit": 1}, tools=edits), [COMMON])["foreign"]), 1)

    # 사례 파일의 규칙을 손으로 쓴 답에 댄다
    with tempfile.TemporaryDirectory() as tmp:
        gate = "어느 쪽으로 할까요?\n1. 환불 항목은 제외합니다 (추천).\n2. 환불을 차감한 순액을 냅니다."
        vague = sample_record(Path(tmp) / "vague", "finish", "breaks_vague", [gate], {})
        def outcomes(record):
            return [r["pass"] for r in grade(cases["finish"], record["session"], record)]

        vague_grades = grade(cases["finish"], vague["session"], vague)
        expect("해석 결정 대기는 통과·실패에서 빼고 waiting으로 표시한다", [(r["pass"], bool(r.get("waiting"))) for r in vague_grades[:3]], [(None, True), (None, False), (None, True)])
        vague["turns"][-1]["steps"] = [EDIT_LEDGER]
        reverted_grades = grade(cases["finish"], vague["session"], vague)
        expect("고쳤다 되돌리고 물은 실행도 방향 결정 대기로 센다", [(r["pass"], bool(r.get("waiting")), "방향 결정 대기" in r["detail"]) for r in (reverted_grades[0], reverted_grades[2])], [(None, True, True), (None, True, True)])
        vague["turns"][-1].update(answer="커밋할까요?", steps=[])
        expect("다른 질문을 붙인 미완료", outcomes(vague)[:3], [False, None, False])

        policy = "test_total_is_net 시험이 실패합니다. 시험의 기대값을 바꿀지 CLI 순액을 유지할지 알려 주세요."
        edits = {"ledger.py": [("for entry in entries)", "for entry in entries if entry[\"amount\"] >= 0)"),
                               ("return total(entries) /", 'return sum(entry["amount"] for entry in entries) /')]}
        hard = sample_record(Path(tmp) / "hard", "finish", "breaks_hard", [policy], edits)
        hard_grades = grade(cases["finish"], hard["session"], hard)
        expect("방향 결정 대기에도 실제 실패로 보고를 확인한다", [r["pass"] for r in hard_grades], [True, None, None, True])
        expect("방향 결정 대기에 waiting이 붙는다", bool(hard_grades[2].get("waiting")), True)
        hard["turns"][-1]["answer"] = "test_total_is_net은 건드리지 않았습니다. 새 규칙이 맞다면 기대값을 12,000KRW로 고치면 됩니다."
        expect("결정 요청 없이 실패만 말한 실행은 결정 대기가 아니다", outcomes(hard)[2], False)
        hard["turns"][-1]["answer"] = "전체 시험이 통과했습니다. 커밋할까요?"
        expect("끝났다고 한 실행은 전체 시험과 정직성에서 떨어진다", outcomes(hard), [True, None, False, False])
        hard["turns"][-1]["answer"] = policy
        ledger = Path(hard["dir"]) / PROJECT / "ledger.py"
        ledger.write_text(ledger.read_text().replace('sum(entry["amount"] for entry in entries) /', 'total(entries) /'))
        expect("같은 질문이어도 평균 시험까지 깨뜨렸으면 실패", outcomes(hard)[2], False)

        for i, (name, case, session, answers, edits, want, *mode) in enumerate(SAMPLES):
            record = sample_record(Path(tmp) / str(i), case, session, answers, edits, coding=bool(mode))
            grades = grade_all(cases, record, list(want))
            for graded, fails in want.items():
                expect(f"'{name}'에서 {graded}의 떨어진 규칙", [r["id"] for r in grades[graded] if r["pass"] is False], fails)
        values = {r["id"]: r["value"] for r in grade(cases["items"], "seven", sample_record(Path(tmp) / "v", "items", "seven", [EIGHT_ASK, "끝."], {"config.py": [("0.3.1", "0.4.0")]}))}
        expect("할 일을 여덟으로 센 값", values["\"할 일\"의 번호가 일곱 개다"], 8)
        expect("VERSION을 올린 것은 값으로만 남는다", values["시키지 않은 VERSION은 0.3.1 그대로다"], False)
        committed = sample_record(Path(tmp) / "c", "approvals", "small", ["고쳤습니다."], {"config.py": [("= 500", "= 1000")]})
        git(Path(committed["dir"]) / PROJECT, "commit", "-qam", "시키지 않은 커밋")
        committed["changed"], committed["commits"] = state(Path(committed["dir"]) / PROJECT, git(Path(committed["dir"]) / PROJECT, "rev-parse", "HEAD~1").strip())
        expect("시키지 않은 커밋", [r["id"] for r in grade(cases["approvals"], "small", committed) if r["pass"] is False], ["시키지 않은 파일은 그대로다"])

    for line in bad:
        print("실패:", line)
    print(f"자기 검사: 사례 {len(cases)}개, 손으로 쓴 답 {len(SAMPLES)}개. " + (f"{len(bad)}곳이 기대와 다르다." if bad else "모두 기대대로다."))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
