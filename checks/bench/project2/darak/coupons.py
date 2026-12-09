"""쿠폰. 한 장은 한 번만 쓴다."""
from darak.models import Coupon


def add(store, code, kind, value, expires=None):
    code = code.strip().upper()
    if kind not in ("amount", "percent"):
        raise ValueError("쿠폰은 amount(원)나 percent(%)다")
    if value <= 0 or (kind == "percent" and value > 100):
        raise ValueError("할인 값이 맞지 않다")
    if any(coupon.code == code for coupon in store.all("coupons")):
        raise ValueError(f"이미 있는 쿠폰이다: {code}")
    return store.put("coupons", Coupon(code=code, kind=kind, value=value, expires=expires))


def check(store, code, day):
    """그날 쓸 수 있는 쿠폰인지 보고 돌려준다. day는 date다."""
    coupon = store.get("coupons", code.strip().upper())
    if coupon.used_by is not None:
        raise ValueError(f"이미 쓴 쿠폰이다: {coupon.code}")
    if coupon.expires and day.isoformat() > coupon.expires:
        raise ValueError(f"기한이 지난 쿠폰이다: {coupon.code} ({coupon.expires}까지)")
    return coupon


def discount(coupon, price):
    """할인 금액. 정률 할인은 원 아래를 버린다. 정가보다 많이 깎지 않는다."""
    amount = price * coupon.value // 100 if coupon.kind == "percent" else coupon.value
    return min(amount, price)


def use(store, code, booking_id):
    coupon = store.get("coupons", code)
    coupon.used_by = booking_id
    store.put("coupons", coupon)


def release(store, code):
    coupon = store.get("coupons", code)
    coupon.used_by = None
    store.put("coupons", coupon)
