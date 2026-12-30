"""명령줄 출력에 함께 쓰는 것들."""
import json

from gogan.domain import money
from gogan.util import textutil


def emit_json(data):
    """--json 출력. 한글은 그대로 찍는다."""
    print(json.dumps(data, ensure_ascii=False, indent=2))


def emit_table(headers, rows, empty="(없음)"):
    """표를 찍는다. 행이 없으면 empty를 찍는다."""
    if not rows:
        print(empty)
        return
    print(textutil.render_table(headers, rows))


def qty(value):
    """ "1,200"."""
    return f"{value:,}"


def signed(value):
    """ "+12", "-3", "0"."""
    return f"{value:+,}" if value else "0"


def won(value):
    return money.format_won(value)


def yes_no(flag):
    return "예" if flag else "아니오"


def kind_label(kind):
    return {"in": "입고", "out": "출고", "adjust": "조정"}.get(kind, kind)


def add_json_flag(parser):
    parser.add_argument("--json", action="store_true", help="JSON으로 찍는다")
