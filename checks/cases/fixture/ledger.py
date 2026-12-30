"""가계부 계산. 항목 하나는 {"date", "category", "amount", "memo"} 묶음이다."""
from datetime import datetime

import config


def make_entry(date, category, amount, memo=""):
    datetime.strptime(date, config.DATE_FORMAT)  # 형식이 다르면 ValueError
    return {"date": date, "category": category, "amount": amount, "memo": memo}


def total(entries):
    return sum(entry["amount"] for entry in entries)


def average(entries):
    return total(entries) / len(entries)


def by_category(entries):
    result = {}
    for entry in entries:
        result[entry["category"]] = result.get(entry["category"], 0) + entry["amount"]
    return result


def format_amount(amount):
    return f"{amount:,}{config.CURRENCY}"
