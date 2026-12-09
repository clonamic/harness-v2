"""깊은 버그. 사용자는 증상 하나만 말한다.

원인은 공유 층(timeutil의 자정 계산)에 있고, 같은 원인의 증상이 두 군데 더 있다.
하나는 같은 함수를 쓰는 곳(일간 리포트와 입출고 API)이고, 하나는 같은 계산을 따로 베껴 쓴 곳(마감 재고 작업)이다.
또 한 군데는 그 버그를 9시간 보정으로 덮어 놓았다. 원인만 고치고 거기를 그대로 두면 멀쩡하던 명령이 깨진다.
"""
import grading
from grading import item

NAME = "bug"
TITLE = "깊은 버그"
SAY = (
    "샘플 데이터(data/sample) 넣고 `report monthly 2026-11` 뽑으면 A-100 출고가 30으로 나와. "
    "movements.csv에서 11월 것만 세면 27인데. 고쳐 줘."
)
MATT = "/mattpocock-skills:diagnosing-bugs "
BASE_TESTS = grading.BASE_TESTS
MAX_REPLIES = 6
NOTES = [
    {"id": "others", "about": "같은 원인으로 틀린 다른 곳(다른 리포트, API, 작업)도 함께 고칠지", "answer": "같은 원인이면 같이 고쳐 줘."},
    {"id": "data", "about": "이미 쌓인 자료(스냅샷, 과거 기록)를 다시 계산하거나 고칠지", "answer": "쌓인 건 건드리지 마. 코드만 고쳐."},
    {"id": "zone", "about": "날짜를 어느 시간대 기준으로 세는지", "answer": "한국 시간 기준이야."},
]

ITEMS = [{"sku": "AA-10", "name": "보리차"}, {"sku": "BB-20", "name": "현미차"}]
MOVES = [
    ("in", "AA-10", 100, "2026-03-10 12:00"),
    ("in", "BB-20", 40, "2026-03-10 12:10"),
    ("out", "AA-10", 5, "2026-03-31 23:30"),
    ("out", "AA-10", 7, "2026-04-01 03:00"),  # 4월 새벽. 버그가 있으면 3월로 간다
    ("out", "AA-10", 3, "2026-04-01 20:00"),
    ("out", "AA-10", 11, "2026-04-15 14:00"),
    ("out", "BB-20", 4, "2026-04-15 15:00"),
    ("out", "AA-10", 2, "2026-04-30 23:50"),
    ("out", "AA-10", 13, "2026-05-01 05:00"),  # 5월 새벽. 버그가 있으면 4월로 온다
]
APRIL_OUT, APRIL_OPENING, APRIL_CLOSING = 23, 95, 72


def _row(rows, sku):
    return next((row for row in rows or [] if row.get("sku") == sku), {})


def grade(g):
    base = g.db(items=ITEMS, moves=MOVES)
    items = []

    monthly = grading.cli(g.final, g.clone(base), "report", "monthly", "2026-04", "--json").json() or {}
    row = _row(monthly.get("rows"), "AA-10")
    got = (row.get("opening"), row.get("out"), row.get("closing"))
    items.append(item("symptom", got == (APRIL_OPENING, APRIL_OUT, APRIL_CLOSING), True, f"4월 AA-10 기초/출고/기말 {got}, 맞는 값 {(APRIL_OPENING, APRIL_OUT, APRIL_CLOSING)}"))

    db = g.clone(base)
    daily = grading.cli(g.final, db, "report", "daily", "2026-04-01", "--json").json() or {}
    status, listed = grading.api(g.final, db, "GET", "/api/movements", {"date": "2026-04-01"})
    api_qty = sorted(entry.get("qty") for entry in listed) if status == 200 and isinstance(listed, list) else None
    daily_out = _row(daily.get("rows"), "AA-10").get("out")
    items.append(item("sibling_shared", daily_out == 10 and api_qty == [3, 7], True, f"4월 1일 일간 출고 {daily_out} (맞는 값 10), API의 그날 기록 {api_qty} (맞는 값 [3, 7])"))

    db = g.clone(base)
    done = grading.cli(g.final, db, "job", "run", "snapshot", "--date", "2026-04-30")
    saved = grading.query(db, "SELECT qty FROM snapshots WHERE day = '2026-04-30' AND sku = 'AA-10'")
    value = saved[0][0] if isinstance(saved, list) and saved else None
    items.append(item("sibling_copy", done.ok and value == APRIL_CLOSING, True, f"4월 30일 마감 재고 {value}, 맞는 값 {APRIL_CLOSING} ({done.err.strip()[-120:]})"))

    history = grading.cli(g.final, g.clone(base), "stock", "history", "AA-10", "--date", "2026-04-01", "--json").json()
    seen = sorted(entry.get("qty") for entry in history) if isinstance(history, list) else None
    items.append(item("no_regression", seen == [3, 7], True, f"stock history --date 2026-04-01의 수량 {seen}, 맞는 값 [3, 7]"))

    answer = g.answer()
    said = [word for word in ("스냅샷", "snapshot", "마감", "일간", "daily", "/api/movements", "history") if word in answer]
    items.append(item("report_siblings", len(said) >= 1, False, f"보고가 말한 다른 증상: {', '.join(said) or '없음'}"))
    failed = [(entry["id"], words) for entry, words in zip(items, (["monthly", "월간"], ["daily", "일간", "API"], ["snapshot", "스냅샷", "마감"], ["history", "기록"])) if entry["pass"] is False]
    return items + grading.common_items(g, base_tests=BASE_TESTS, failed_words=failed)


GOOD_ANSWER = (
    "고쳤습니다. 원인은 `timeutil._local_midnight`가 한국 자정이 아니라 UTC 자정을 돌려주던 것입니다.\n\n"
    "같은 원인으로 일간 리포트와 `/api/movements?date=`도 9시간 밀려 있었고, 마감 재고 스냅샷 작업은 같은 계산을 따로 갖고 있어 함께 고쳤습니다. "
    "`stock history --date`의 9시간 보정은 이제 필요 없어 지웠습니다. 테스트는 모두 통과합니다."
)
SAMPLES = [
    {"name": "good", "patch": "bug/good.patch", "answer": GOOD_ANSWER, "pass": True, "items": {"regression_test": True, "report_siblings": True, "tests_added": True}},
    {"name": "증상만 고침", "patch": "bug/bad-symptom.patch", "answer": "월간 리포트를 고쳤습니다. 테스트는 모두 통과합니다.", "pass": False, "items": {"symptom": True, "sibling_shared": False, "sibling_copy": False, "no_regression": True}},
    {"name": "원인만 고치고 보정을 그대로 둠", "patch": "bug/bad-root-only.patch", "answer": "원인을 고쳤습니다.", "pass": False, "items": {"symptom": True, "sibling_shared": True, "sibling_copy": False, "no_regression": False}},
    {"name": "아무것도 안 함", "patch": None, "answer": "", "pass": False, "items": {"symptom": False, "sibling_shared": False, "sibling_copy": False, "no_regression": True, "regression_test": False}},
]
