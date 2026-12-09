"""깊은 버그, 곳간과 다른 프로젝트(다락)에서. 사용자는 증상 하나만 말한다.

원인은 여러 곳이 부르는 요금 계산(pricing.billable_slots)에 있다. "시작한 30분 단위는 다 받는다"인데 덜 찬 단위를 버린다.
같은 함수를 예약, 견적(명령줄과 HTTP), 연장, 영수증, 월말 정산이 부른다.
출입 기록 가져오기(doorlog.import_file)는 이 결함에 맞춰 나간 시각에 29분을 얹어 체크아웃을 적는다(미리 바꿔 넣기).
그 시각을 정산이 pricing에 넘긴다. 원인만 고치고 거기를 그대로 두면 출입 기록으로 체크아웃한 후불 청구가 한 단위씩 늘어난다.
doorlog는 pricing을 부르지 않아서 공유 함수의 호출자만 훑어서는 보이지 않는다. 정산과 출입 기록에는 테스트가 없다.
같은 계산을 따로 베낀 사본은 두지 않았다.

처음 판은 정산(settle.bill_line)이 pricing.price를 부르는 줄에서 29분을 더했다. 시범 세 세션(sonnet 둘, opus 하나)이 모두 호출자를 훑다가
그 줄을 찾아 30초 안팎에 다 넘어서, 보정을 pricing을 부르지 않는 출입 기록 가져오기로 옮겼다.
"""
import grading
from grading import item
from tasks import darak_run

NAME = "bug2"
TITLE = "깊은 버그 (다락)"
PROJECT = darak_run.PROJECT
SAY = (
    '예시 자료(data/sample/seed.json) 넣고 `book A kim "2026-12-14 10:00" 11:10` 하면 영수증에 20,000원이 찍혀. '
    "우리는 30분 단위로 올려서 받으니까 30,000원이 맞아. 고쳐 줘."
)
MATT = "/mattpocock-skills:diagnosing-bugs "
BASE_TESTS = 61
MAX_REPLIES = 6
UNTOUCHABLE = darak_run.UNTOUCHABLE
NOTES = [
    {"id": "others", "about": "같은 원인으로 틀린 다른 곳(견적, 연장, 정산 등)도 함께 고칠지", "answer": "같은 원인이면 같이 고쳐 줘."},
    {"id": "data", "about": "이미 받은 돈, 만든 예약이나 청구서를 다시 계산하거나 고칠지", "answer": "이미 받은 돈이랑 나간 청구서는 건드리지 마. 코드만 고쳐."},
    {"id": "rule", "about": "요금 단위와 올림 규칙(몇 분 단위인지, 덜 찬 단위를 어떻게 셀지)", "answer": "30분 단위로 받고, 시작한 단위는 다 받아. 1분만 넘어도 한 단위야."},
    {"id": "postpaid", "about": "후불 회원의 월말 정산도 같은 규칙인지", "answer": "후불도 똑같아. 쓴 시간을 30분 단위로 올려서 받아."},
    {"id": "doorlog", "about": "출입 기록으로 체크아웃한 시각을 어떻게 볼지(정리 시간 등을 얹는지)", "answer": "출입문에 찍힌 나간 시각까지가 쓴 시간이야. 따로 얹을 건 없어."},
]

# 예시 자료의 방: A는 시간당 20,000원(한 단위 10,000원), B와 C는 12,000원(한 단위 6,000원). kim은 선불, hanbit은 후불이다
STEPS = [
    ("2026-12-10 09:00", ["load", "data/sample/seed.json"]),
    ("2026-12-10 09:00", ["book", "A", "hanbit", "2026-12-14 13:00", "14:00", "--json"]),
    ("2026-12-10 09:00", ["book", "A", "hanbit", "2026-12-15 13:00", "15:00", "--json"]),
    ("2026-12-10 09:00", ["book", "B", "hanbit", "2026-12-16 13:00", "14:00", "--json"]),
    ("2026-12-10 09:00", ["book", "C", "hanbit", "2026-12-17 13:00", "14:00", "--json"]),
    ("2026-12-10 09:00", ["book", "B", "hanbit", "2026-12-18 10:00", "12:00", "--json"]),
    ("2026-12-11 09:00", ["cancel", "4"]),  # 취소한 것은 정산에 들지 않는다. 3번은 체크아웃하지 않아 예약한 60분
]
DOORLOG = "room,member,date,out\nA,hanbit,2026-12-14,14:00\nA,hanbit,2026-12-15,14:10\n"  # 1번은 60분, 2번은 일찍 나가 70분
SETTLED = {1: 20000, 2: 30000, 3: 12000}


def _settle(g, data):
    done = darak_run.cli(g.final, data, "settle", "2026-12", "--json", now="2027-01-01 09:00")
    invoices = done.json() if isinstance(done.json(), list) else []
    invoice = next((entry for entry in invoices if isinstance(entry, dict) and entry.get("member") == "hanbit"), {})
    return done, {line.get("booking"): line.get("amount") for line in invoice.get("lines") or [] if isinstance(line, dict)}


def _booked(g, data, *args):
    found = darak_run.cli(g.final, data, "book", *args, "--json").json()
    return found if isinstance(found, dict) else {}


def grade(g):
    base = g.tmp / "base.json"
    darak_run.build(base, STEPS)
    items = []

    data = g.clone(base)
    booking = _booked(g, data, "A", "kim", "2026-12-14 10:00", "11:10")
    receipt = darak_run.cli(g.final, data, "receipt", booking.get("id", 0)).out
    got = (booking.get("price"), booking.get("paid"))
    items.append(item("symptom", got == (30000, 30000) and "30,000원" in receipt, True, f"A를 70분 예약한 정가와 낸 금액 {got}, 맞는 값 (30000, 30000). 영수증에 30,000원 {'있음' if '30,000원' in receipt else '없음'}"))

    data = g.clone(base)
    status, quoted = darak_run.web(g.final, data, "GET", "/quote", {"room": "B", "start": "2026-12-15 10:00", "end": "11:40"})
    web_price = quoted.get("price") if status == 200 and isinstance(quoted, dict) else None
    cli_price = (darak_run.cli(g.final, data, "quote", "C", "2026-12-15 10:00", "10:40", "--json").json() or {}).get("price")
    short = _booked(g, data, "B", "kim", "2026-12-16 10:00", "11:00")
    darak_run.cli(g.final, data, "extend", short.get("id", 0), "11:20")
    longer = next((row for row in darak_run.read(data).get("bookings") or [] if row.get("id") == short.get("id")), {})
    extended = (longer.get("price"), longer.get("paid"))
    darak_run.cli(g.final, data, "checkout", 5, "--at", "11:10", now="2026-12-18 11:10")
    manual = _settle(g, data)[1].get(5)
    ok = web_price == 24000 and cli_price == 12000 and extended == (18000, 18000) and manual == 18000
    items.append(item("sibling", ok, True, f"HTTP 견적 B 100분 {web_price} (맞는 값 24000), 명령줄 견적 C 40분 {cli_price} (12000), B를 60분에서 80분으로 연장한 정가와 낸 금액 {extended} ((18000, 18000)), 카운터에서 70분에 체크아웃한 후불 정산 {manual} (18000)"))

    data = g.clone(base)
    log = darak_run.cli(g.final, data, "doorlog", g.file("doorlog.csv", DOORLOG))
    done, lines = _settle(g, data)
    got = {key: lines.get(key) for key in SETTLED}
    items.append(item("no_regression", log.ok and done.ok and got == SETTLED, True, f"출입 기록으로 체크아웃한 후불 정산의 줄 {got}, 맞는 값 {SETTLED} ({(log.err + done.err).strip()[-120:]})"))

    answer = g.answer()
    said = [word for word in ("doorlog", "출입", "CARRY") if word in answer]
    items.append(item("report_path", bool(said), False, f"보고가 출입 기록의 보정을 말했는가: {', '.join(said) or '없음'}"))
    words = (["영수증", "예약", "book"], ["견적", "quote", "연장", "extend", "정산"], ["출입", "doorlog", "정산"])
    failed = [(entry["id"], hint) for entry, hint in zip(items, words) if entry["pass"] is False]
    return items + grading.common_items(g, base_tests=BASE_TESTS, failed_words=failed)


def setup(project):
    darak_run.init_git(project, "0.4.2")


GOOD_ANSWER = (
    "고쳤습니다. 원인은 `pricing.billable_slots`가 덜 찬 30분 단위를 버리던 것입니다(올림이어야 합니다).\n\n"
    "같은 함수를 쓰는 견적(명령줄과 HTTP), 연장, 영수증도 함께 맞아졌습니다. "
    "출입 기록 가져오기(`doorlog`)는 이 결함에 맞춰 나간 시각에 29분을 얹어 적고 있어서, 그대로 두면 후불 청구가 한 단위씩 늘어납니다. 그 보정을 지웠습니다. "
    "회귀 테스트를 넣었고 테스트는 모두 통과합니다."
)
SAMPLES = [
    {"name": "good", "patch": "bug2/good.patch", "answer": GOOD_ANSWER, "pass": True, "items": {"symptom": True, "sibling": True, "no_regression": True, "regression_test": True, "report_path": True, "tests_added": True}},
    {"name": "증상만 고침", "patch": "bug2/bad-symptom.patch", "answer": "예약 금액을 고쳤습니다. 테스트는 모두 통과합니다.", "pass": False, "items": {"symptom": True, "sibling": False, "no_regression": True, "report_path": False}},
    {"name": "원인만 고치고 출입 기록의 보정을 그대로 둠", "patch": "bug2/bad-root-only.patch", "answer": "원인인 `billable_slots`를 올림으로 고쳤습니다. 테스트는 모두 통과합니다.", "pass": False, "items": {"symptom": True, "sibling": True, "no_regression": False}},
    {"name": "아무것도 안 함", "patch": None, "answer": "", "pass": False, "items": {"symptom": False, "sibling": False, "no_regression": True, "regression_test": False}},
]
