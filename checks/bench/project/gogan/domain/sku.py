"""품목 코드(SKU) 규칙.

SKU는 영문 대문자와 숫자를 하이픈으로 이은 것이다. 예: A-100, TEA-GRN-250.
"""
import re

from gogan.domain.errors import ValidationError

MAX_LENGTH = 24
PATTERN = re.compile(r"^[A-Z0-9]+(?:-[A-Z0-9]+)*$")


def normalize_sku(text):
    """앞뒤 공백을 떼고 대문자로 바꾼다. 안쪽 공백과 밑줄은 하이픈으로 본다."""
    if text is None:
        return ""
    cleaned = re.sub(r"[\s_]+", "-", str(text).strip())
    return cleaned.upper()


def is_valid_sku(text):
    return bool(text) and len(text) <= MAX_LENGTH and bool(PATTERN.match(text))


def validate_sku(text):
    """정규화한 SKU를 돌려준다. 규칙에 안 맞으면 ValidationError다."""
    sku = normalize_sku(text)
    if not sku:
        raise ValidationError("SKU가 비어 있다")
    if len(sku) > MAX_LENGTH:
        raise ValidationError(f"SKU가 너무 길다 ({MAX_LENGTH}자까지): {sku}")
    if not PATTERN.match(sku):
        raise ValidationError(f"SKU에 쓸 수 없는 글자가 있다: {sku}")
    return sku


def family(sku):
    """첫 하이픈 앞부분. "TEA-GRN-250"이면 "TEA"다."""
    return sku.split("-", 1)[0]
