"""금액. 원 단위 정수로만 다룬다. 소수는 쓰지 않는다."""

VAT_RATE_PERCENT = 10


def format_won(amount):
    """ "12,000원"."""
    return f"{amount:,}원"


def parse_won(text):
    """ "12,000원", "12000"을 정수로 읽는다."""
    cleaned = str(text).replace(",", "").replace("원", "").strip()
    if not cleaned or not cleaned.lstrip("-").isdigit():
        raise ValueError(f"금액을 읽을 수 없다: {text!r}")
    return int(cleaned)


def round_half_up(numerator, denominator):
    """정수 나눗셈을 반올림한다. 0.5는 올린다."""
    if denominator <= 0:
        raise ValueError("나누는 수는 0보다 커야 한다")
    sign = -1 if numerator < 0 else 1
    return sign * ((abs(numerator) * 2 + denominator) // (denominator * 2))


def vat_of(supply_amount):
    """공급가액의 부가세."""
    return round_half_up(supply_amount * VAT_RATE_PERCENT, 100)


def with_vat(supply_amount):
    return supply_amount + vat_of(supply_amount)


def supply_from_total(total):
    """부가세를 포함한 금액에서 공급가액을 거꾸로 구한다."""
    return round_half_up(total * 100, 100 + VAT_RATE_PERCENT)


def line_amount(qty, unit_cost):
    return qty * unit_cost


def average_cost(total_amount, total_qty):
    """평균 단가. 수량이 0이면 0이다."""
    if total_qty <= 0:
        return 0
    return round_half_up(total_amount, total_qty)
