"""하네스 집에서 읽는 것. 플러그인마다 있는 hook.py와 등급 스킬의 settings.py가 함께 쓴다.

하네스 집은 CLONAMIC_HARNESS_HOME, 없으면 ~/.clonamic이다. 여기서는 읽기만 한다.

    harness.json      사용자의 설정. 여기서는 language, tone, confirm 셋만 읽는다. 나머지 열쇠는 settings.py가 맡는다.
    agent_config.md   사용자의 개인 규칙. 공통 훅이 세션을 시작할 때 상시 글 뒤에 넣는다.
    agent_coding.md   사용자의 개인 코딩 규칙. 코딩 훅이 clonamic-mode가 켜지는 턴에 넣는다.

읽지 못하면 없는 것으로 친다. 사용자의 작업을 막지 않는다. 설정 파일을 읽지 못했거나 못 쓰는 값이 있으면
problems()가 그 까닭을 돌려주고, 훅이 사용자에게 세션에 한 번 알린다.
"""
import json
import os
from pathlib import Path

HOME = Path(os.environ.get("CLONAMIC_HARNESS_HOME") or Path.home() / ".clonamic")
SETTINGS = HOME / "harness.json"
# 사용자가 고르는 몸가짐. 첫 값이 기본값이다.
CHOICES = {
    "language": ("ko", "follow"),  # ko: 답을 한국어로 쓴다. follow: 사용자가 쓴 언어로 쓴다
    "tone": ("polite", "follow"),  # polite: 존댓말로 쓴다. follow: 사용자가 반말이면 반말로 쓴다
    "confirm": ("big", "off"),  # big: 큰 쓰기 작업은 시작 확인을 받는다. off: 의도 줄만 보이고 바로 시작한다
}
DEFAULTS = {key: values[0] for key, values in CHOICES.items()}
PERSONAL_MAX = 8000  # 개인 규칙 파일에서 넣는 글자의 상한


def choices(data):
    """설정 → (CHOICES의 열쇠마다 쓸 값, 무시한 값마다 (열쇠, 값)). 없거나 못 쓰는 값은 기본값이다."""
    data = data if isinstance(data, dict) else {}
    chosen, ignored = dict(DEFAULTS), []
    for key, values in CHOICES.items():
        if key not in data:
            continue
        if data[key] in values:
            chosen[key] = data[key]
        else:
            ignored.append((key, data[key]))
    return chosen, ignored


def read():
    """설정 파일 → (고른 값, 기본값으로 돈 까닭마다 한 줄). 파일이 없으면 까닭 없이 기본값이다."""
    try:
        data = json.loads(SETTINGS.read_bytes())
    except FileNotFoundError:
        return dict(DEFAULTS), []
    except (OSError, ValueError):
        data = None
    if not isinstance(data, dict):
        return dict(DEFAULTS), [f"설정 파일을 읽지 못해 답의 언어, 말투, 시작 확인을 기본값으로 썼습니다({SETTINGS}). 파일을 고치거나 지워 주세요."]
    picked, ignored = choices(data)
    return picked, [
        f"설정 파일의 {key} 값 {json.dumps(value, ensure_ascii=False)}은 쓸 수 없어 기본값({DEFAULTS[key]})으로 썼습니다({SETTINGS}). 쓸 수 있는 값: {', '.join(CHOICES[key])}."
        for key, value in ignored
    ]


def chosen():
    """설정 파일에서 고른 값. 파일이 없거나 읽지 못하면 기본값이다."""
    return read()[0]


def problems():
    """설정 파일 때문에 기본값으로 돈 까닭. 훅이 사용자에게 한 번 알린다."""
    return read()[1]


def personal(name, header, room):
    """개인 규칙 파일을 머리 줄과 함께 넣을 글로 만든다. 파일이 없거나 비었거나 읽지 못하면 None이다.

    header의 {path}는 파일의 경로다. room(글)은 그 글이 들어갈 자리가 있는지 답한다.
    넣는 글은 PERSONAL_MAX자까지이고, 자리가 모자라면 그보다 더 줄인다. 줄였으면 잘렸다는 줄을 붙인다.
    """
    path = HOME / name
    try:
        body = path.read_text(encoding="utf-8").strip()
    except (OSError, ValueError):
        return None
    if not body:
        return None
    head = header.format(path=path)

    def block(size):
        if size >= len(body):
            return f"{head}\n\n{body}"
        return f"{head}\n\n{body[:size].rstrip()}\n\n(파일이 길어 앞의 {size}자까지만 넣었다. 나머지는 이 파일에 있다.)"

    size = min(len(body), PERSONAL_MAX)
    while size > 0 and not room(block(size)):
        size -= max(1, size // 20)
    return block(size) if size > 0 else None
