"""발주 제안 규칙.

지금 규칙은 단순하다. 재고가 재주문점 이하로 내려가면 품목에 적힌 재주문 수량만큼 제안한다.
수량은 박스 단위로 올린다.
"""
from dataclasses import dataclass

from gogan.domain import quantity


@dataclass
class Suggestion:
    sku: str
    name: str
    stock: int
    reorder_point: int
    qty: int
    supplier_id: int | None = None
    supplier_name: str = ""

    def as_dict(self):
        return {
            "sku": self.sku,
            "name": self.name,
            "stock": self.stock,
            "reorder_point": self.reorder_point,
            "qty": self.qty,
            "supplier_id": self.supplier_id,
            "supplier_name": self.supplier_name,
        }


def needs_reorder(stock, reorder_point):
    """재주문점이 0이면 발주 관리를 하지 않는 품목이다."""
    return reorder_point > 0 and stock <= reorder_point


def suggested_qty(reorder_qty, pack_size):
    """제안 수량. 재주문 수량이 없으면 한 박스다."""
    base = reorder_qty if reorder_qty > 0 else max(pack_size, 1)
    return quantity.round_up_to_pack(base, pack_size)


def suggest(item, stock, supplier_name=""):
    """품목 하나의 제안. 필요 없으면 None이다. item은 sku, name, reorder_point, reorder_qty, pack_size, supplier_id를 가진 딕셔너리다."""
    if not needs_reorder(stock, item["reorder_point"]):
        return None
    return Suggestion(
        sku=item["sku"],
        name=item["name"],
        stock=stock,
        reorder_point=item["reorder_point"],
        qty=suggested_qty(item["reorder_qty"], item["pack_size"]),
        supplier_id=item.get("supplier_id"),
        supplier_name=supplier_name,
    )


def group_by_supplier(suggestions):
    """공급처별로 묶는다. 공급처가 없는 것은 None 아래에 모인다."""
    groups = {}
    for suggestion in suggestions:
        groups.setdefault(suggestion.supplier_id, []).append(suggestion)
    return groups
