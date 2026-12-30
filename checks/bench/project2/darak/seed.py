"""예시 자료 넣기. data/sample/seed.json 같은 파일에서 방, 회원, 쿠폰을 읽는다."""
import json
from pathlib import Path

from darak import coupons, members, rooms


def load(store, path):
    """넣은 수를 돌려준다. 이미 있는 것은 건너뛴다."""
    spec = json.loads(Path(path).read_text(encoding="utf-8"))
    counts = {"rooms": 0, "members": 0, "coupons": 0}
    have = {kind: {getattr(record, "code" if kind == "coupons" else "id") for record in store.all(kind)} for kind in counts}
    for room in spec.get("rooms", []):
        if room["id"].upper() not in have["rooms"]:
            rooms.add(store, room["id"], room["name"], room["hourly"], room.get("capacity", 4))
            counts["rooms"] += 1
    for member in spec.get("members", []):
        if member["id"].lower() not in have["members"]:
            members.add(store, member["id"], member["name"], member.get("phone", ""), member.get("plan", "prepaid"))
            counts["members"] += 1
    for coupon in spec.get("coupons", []):
        if coupon["code"].upper() not in have["coupons"]:
            coupons.add(store, coupon["code"], coupon["kind"], coupon["value"], coupon.get("expires"))
            counts["coupons"] += 1
    return counts
