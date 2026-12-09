"""재고 금액 평가. 품목에 적힌 단가(unit_cost)를 쓰는 간단한 방식과, 입고 이력으로 구하는 이동 평균 방식이 있다."""
from gogan.domain import money


def value_at_cost(items, stock):
    """품목 단가 × 재고. (품목별 금액, 합계)를 돌려준다. 재고가 없는 품목은 뺀다."""
    lines, total = [], 0
    for item in items:
        qty = stock.get(item.sku, 0)
        if qty <= 0:
            continue
        amount = money.line_amount(qty, item.unit_cost)
        lines.append({"sku": item.sku, "name": item.name, "qty": qty, "unit_cost": item.unit_cost, "amount": amount})
        total += amount
    return lines, total


def moving_average(movements, fallback_cost=0):
    """입출고를 시각순으로 따라가며 이동 평균 단가를 구한다.

    movements는 (kind, qty, unit_cost) 목록이다. 입고에 단가가 없으면 fallback_cost를 쓴다.
    (남은 수량, 평균 단가)를 돌려준다.
    """
    qty, amount = 0, 0
    for kind, moved, unit_cost in movements:
        if kind == "in":
            cost = unit_cost if unit_cost else fallback_cost
            qty += moved
            amount += moved * cost
        elif kind == "out":
            average = money.average_cost(amount, qty)
            taken = min(moved, qty)
            qty -= taken
            amount -= taken * average
        else:  # 조정은 지금 평균 단가로 늘리거나 줄인다
            average = money.average_cost(amount, qty) or fallback_cost
            qty += moved
            amount += moved * average
        if qty <= 0:
            qty, amount = max(qty, 0), 0
    return qty, money.average_cost(amount, qty)


def share_by_family(lines):
    """SKU 앞부분(계열)별 금액 합계."""
    totals = {}
    for line in lines:
        key = line["sku"].split("-", 1)[0]
        totals[key] = totals.get(key, 0) + line["amount"]
    return dict(sorted(totals.items(), key=lambda pair: (-pair[1], pair[0])))
