"""방."""
from darak.models import Room


def _norm(room_id):
    return room_id.strip().upper()


def add(store, room_id, name, hourly, capacity=4):
    room_id = _norm(room_id)
    if not room_id:
        raise ValueError("방 번호가 비었다")
    if hourly <= 0 or hourly % 2:
        raise ValueError("시간당 요금은 0보다 큰 짝수(원)여야 한다")  # 30분 요금으로 반을 나눈다
    if capacity <= 0:
        raise ValueError("정원은 1명 이상이어야 한다")
    if any(room.id == room_id for room in store.all("rooms")):
        raise ValueError(f"이미 있는 방이다: {room_id}")
    return store.put("rooms", Room(id=room_id, name=name.strip(), hourly=hourly, capacity=capacity))


def get(store, room_id):
    return store.get("rooms", _norm(room_id))


def listing(store, include_retired=False):
    return sorted((room for room in store.all("rooms") if include_retired or room.active), key=lambda room: room.id)


def retire(store, room_id):
    """더 이상 예약을 받지 않는다. 이미 받은 예약은 그대로 둔다."""
    room = get(store, room_id)
    room.active = False
    return store.put("rooms", room)
