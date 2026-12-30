"""회원. 전화번호는 010-1234-5678 꼴로 맞춰 저장한다."""
import re

from darak.models import POSTPAID, PREPAID, Member


def normalize_phone(text):
    """여러 꼴로 적은 휴대전화 번호를 010-1234-5678 꼴로. 알아볼 수 없으면 ValueError."""
    digits = re.sub(r"\D", "", text or "")
    if digits.startswith("82"):
        digits = "0" + digits[2:]
    if not re.fullmatch(r"01\d{8,9}", digits):
        raise ValueError(f"휴대전화 번호가 아니다: {text!r}")
    return f"{digits[:3]}-{digits[3:-4]}-{digits[-4:]}"


def add(store, member_id, name, phone="", plan=PREPAID):
    member_id = member_id.strip().lower()
    if plan not in (PREPAID, POSTPAID):
        raise ValueError(f"결제 방식은 {PREPAID}나 {POSTPAID}다")
    if any(member.id == member_id for member in store.all("members")):
        raise ValueError(f"이미 있는 회원이다: {member_id}")
    phone = normalize_phone(phone) if phone else ""
    if phone and find_by_phone(store, phone):
        raise ValueError(f"같은 번호의 회원이 있다: {phone}")
    return store.put("members", Member(id=member_id, name=name.strip(), phone=phone, plan=plan))


def get(store, member_id):
    return store.get("members", member_id.strip().lower())


def find_by_phone(store, phone):
    phone = normalize_phone(phone)
    return next((member for member in store.all("members") if member.phone == phone), None)
