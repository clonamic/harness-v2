"""도메인 자료 구조. 저장 층은 이 모양으로 주고받는다."""
from dataclasses import asdict, dataclass, field

KINDS = ("in", "out", "adjust")
PO_STATUSES = ("open", "received", "cancelled")


@dataclass
class Item:
    sku: str
    name: str
    unit: str = "EA"
    pack_size: int = 1
    reorder_point: int = 0
    reorder_qty: int = 0
    supplier_id: int | None = None
    unit_cost: int = 0
    archived: bool = False
    created_at: str = ""
    updated_at: str = ""

    def as_dict(self):
        return asdict(self)


@dataclass
class Supplier:
    name: str
    lead_days: int = 3
    contact: str = ""
    id: int | None = None

    def as_dict(self):
        return asdict(self)


@dataclass
class Movement:
    """입고(in), 출고(out), 조정(adjust) 한 건.

    qty는 입고와 출고에서는 늘 양수다. 조정은 늘리면 양수, 줄이면 음수다.
    """

    sku: str
    kind: str
    qty: int
    occurred_at: str
    ref: str = ""
    note: str = ""
    lot_id: int | None = None
    id: int | None = None

    @property
    def signed(self):
        """재고에 더해지는 양."""
        return -self.qty if self.kind == "out" else self.qty

    def as_dict(self):
        return asdict(self)


@dataclass
class Lot:
    sku: str
    lot_no: str
    qty: int
    expires_on: str | None = None
    id: int | None = None

    def as_dict(self):
        return asdict(self)


@dataclass
class PoLine:
    sku: str
    qty: int
    unit_cost: int = 0

    @property
    def amount(self):
        return self.qty * self.unit_cost


@dataclass
class PurchaseOrder:
    supplier_id: int
    status: str = "open"
    created_at: str = ""
    expected_on: str | None = None
    lines: list[PoLine] = field(default_factory=list)
    id: int | None = None

    @property
    def total(self):
        return sum(line.amount for line in self.lines)

    def as_dict(self):
        return {**asdict(self), "total": self.total}
