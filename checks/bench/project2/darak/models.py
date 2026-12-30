"""자료의 꼴. 저장은 store.py가 JSON으로 한다."""
from dataclasses import asdict, dataclass, field, fields

PREPAID, POSTPAID = "prepaid", "postpaid"  # 회원의 결제 방식. 후불은 월말 정산 때 청구한다
BOOKED, CANCELLED, DONE = "booked", "cancelled", "done"  # 예약의 상태


class Record:
    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, data):
        names = {item.name for item in fields(cls)}
        return cls(**{key: value for key, value in data.items() if key in names})


@dataclass
class Room(Record):
    id: str
    name: str
    hourly: int  # 시간당 요금(원)
    capacity: int = 4
    active: bool = True


@dataclass
class Member(Record):
    id: str
    name: str
    phone: str = ""
    plan: str = PREPAID


@dataclass
class Coupon(Record):
    code: str
    kind: str  # "amount"(원) 또는 "percent"(%)
    value: int
    expires: str | None = None  # "YYYY-MM-DD". 그날까지 쓸 수 있다
    used_by: int | None = None  # 쓴 예약의 번호


@dataclass
class Booking(Record):
    id: int
    room: str
    member: str
    start: str
    end: str
    price: int  # 정가
    discount: int = 0  # 쿠폰 할인
    paid: int = 0  # 낸 금액. 후불 회원은 0이다
    coupon: str | None = None
    status: str = BOOKED
    created: str = ""
    checkout: str | None = None  # 체크아웃한 시각. 일찍 나가면 끝 시각보다 이르다


@dataclass
class Entry(Record):
    """장부 한 줄. 금액은 늘 0보다 크고, 돈이 어느 쪽으로 갔는지는 kind가 말한다."""

    id: int
    booking: int | None
    kind: str  # "charge"(결제), "refund"(환불)
    amount: int
    at: str
    note: str = ""


@dataclass
class Invoice(Record):
    """후불 회원의 한 달 청구서."""

    id: int
    member: str
    month: str
    lines: list = field(default_factory=list)  # [{"booking", "room", "minutes", "amount"}]
    total: int = 0
