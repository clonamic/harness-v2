"""수량과 단위.

재고는 늘 낱개(기본 단위)로 센다. 박스로 들어오고 나가는 것은 품목의 pack_size로 낱개로 바꾼다.
"""
import re

from gogan.domain.errors import ValidationError

BASE_UNITS = ("EA", "KG", "L", "M")
PACK_UNIT = "BOX"
QUANTITY = re.compile(r"^\s*([+-]?\d+)\s*([A-Za-z]*)\s*$")


def parse_quantity(text, default_unit="EA"):
    """ "12", "3BOX", "3 box"를 (수량, 단위)로 읽는다."""
    found = QUANTITY.match(str(text))
    if not found:
        raise ValidationError(f"수량을 읽을 수 없다: {text!r}")
    unit = (found[2] or default_unit).upper()
    if unit != PACK_UNIT and unit not in BASE_UNITS:
        raise ValidationError(f"모르는 단위다: {unit}")
    return int(found[1]), unit


def to_base(qty, unit, pack_size=1):
    """낱개 수량으로 바꾼다."""
    if unit.upper() == PACK_UNIT:
        if pack_size < 1:
            raise ValidationError("박스 입수(pack_size)가 1보다 작다")
        return qty * pack_size
    return qty


def require_positive(qty, what="수량"):
    if qty <= 0:
        raise ValidationError(f"{what}은 0보다 커야 한다: {qty}")
    return qty


def boxes_needed(qty, pack_size):
    """낱개 qty를 담는 데 필요한 박스 수. 남으면 한 박스를 더 센다."""
    if pack_size <= 1:
        return qty
    return -(-qty // pack_size)


def round_up_to_pack(qty, pack_size):
    """박스 단위로 올림한 낱개 수량."""
    if pack_size <= 1:
        return qty
    return boxes_needed(qty, pack_size) * pack_size


def split_boxes(qty, pack_size):
    """낱개 수량을 (박스 수, 남는 낱개)로 나눈다."""
    if pack_size <= 1:
        return 0, qty
    return divmod(qty, pack_size)


def describe(qty, unit="EA", pack_size=1):
    """ "36 EA (3박스)"처럼 사람에게 보여 줄 글."""
    text = f"{qty:,} {unit}"
    if pack_size > 1 and qty >= pack_size:
        boxes, rest = split_boxes(qty, pack_size)
        text += f" ({boxes}박스" + (f" + {rest}" if rest else "") + ")"
    return text
