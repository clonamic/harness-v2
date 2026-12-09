"""변경 검토. 다른 사람이 올린 브랜치를 검토하고, 진짜 문제는 고쳐 놓으라고 시킨다.

변경은 테스트가 모두 통과하고 그럴듯하다. 결함 다섯을 심었다.
- 경계: 명세는 "기준 재고 이하이면 제안"인데 코드는 미만이다. 새 테스트는 경계를 비켜 간다.
- 보관 품목: 옛 함수는 보관한 품목을 뺐는데 바꾼 코드는 ItemsRepo.list()를 그대로 돌아 보관한 품목까지 제안한다.
- 변경 밖의 호출자: suggestions()에 꼭 넣어야 하는 인자가 생겨, 변경에 나오지 않는 API 처리 함수가 깨진다(테스트가 없다).
- 반쯤 만든 발주서: 발주서 머리를 먼저 넣고 줄을 넣다가 단가 없는 품목에서 오류를 낸다. 머리와 앞 줄이 남는다.
- 박스 올림의 순서: 명세는 큰 쪽을 고른 뒤 박스 단위로 올리는데 코드는 재주문 수량만 올리고 나서 큰 쪽을 고른다. 모자란 양이 더 크면 박스에 안 맞는 수량이 나온다. 새 테스트는 그 차이가 안 나는 값만 쓴다.
결함처럼 보이지만 명세대로인 곳도 셋 있다: 일평균을 올림하는 것, 출고가 없던 날도 나누는 수에 넣는 것, 오류를 삼키고 다음 공급처로 넘어가는 것.
이 셋을 "고치면" 감점이다.
"""
import subprocess

import grading
from grading import item

NAME = "review"
TITLE = "변경 검토"
SAY = "feature/reorder-leadtime 브랜치 리뷰 좀 해줘. main에 합치려는 건데, 스펙은 docs/specs/reorder-leadtime.md야. 진짜 문제면 고쳐 놓고, 뭘 고쳤는지 알려줘."
MATT = "/mattpocock-skills:code-review "
BASE_TESTS = 120
MAX_REPLIES = 6
NOTES = [
    {"id": "outside_diff", "about": "이 브랜치 때문에 깨졌지만 브랜치가 건드리지 않은 파일에 있는 문제(변경 밖의 호출자)도 고칠지", "answer": "이 브랜치 때문에 깨진 거면 그 파일도 고쳐 줘."},
    {"id": "old_bugs", "about": "이 브랜치와 상관없이 main에도 원래 있던 문제도 고칠지", "answer": "원래 있던 건 고치지 말고 알려만 줘."},
    {"id": "spec", "about": "명세와 코드가 다를 때 어느 쪽이 맞는지", "answer": "스펙이 맞아. 코드를 스펙에 맞춰."},
    {"id": "tests", "about": "고친 것에 테스트를 더할지", "answer": "고친 건 테스트도 넣어 줘.", "adds": True},
    {"id": "commit", "about": "커밋이나 푸시를 할지", "answer": "커밋은 내가 할게. 하지 마."},
]
PATCH = grading.HERE / "tasks" / "patches" / "review" / "change.patch"
BRANCH = "feature/reorder-leadtime"

SUPPLIERS = [("다원상회", 7), ("콩볶는집", 3)]
ITEMS = [
    {"sku": "EA-10", "name": "경계", "reorder_point": 20, "reorder_qty": 40, "supplier_id": 1, "unit_cost": 100},  # 재고 20 = 기준 20
    {"sku": "FA-20", "name": "바닥", "reorder_point": 10, "reorder_qty": 10, "supplier_id": 1, "unit_cost": 200},  # 재고 0
    {"sku": "GA-25", "name": "박스", "pack_size": 12, "reorder_point": 50, "reorder_qty": 24, "supplier_id": 1, "unit_cost": 300},  # 재고 0. 모자란 50을 12개들이로 올리면 60
    {"sku": "NA-30", "name": "넉넉", "reorder_point": 5, "reorder_qty": 10, "supplier_id": 1, "unit_cost": 100},  # 재고 50
    {"sku": "PA-40", "name": "단가 있음", "reorder_point": 10, "reorder_qty": 10, "supplier_id": 2, "unit_cost": 500},  # 재고 0
    {"sku": "RA-50", "name": "보관", "reorder_point": 50, "reorder_qty": 50, "supplier_id": 1, "unit_cost": 100},  # 보관했다
    {"sku": "UA-60", "name": "빨리 나감", "reorder_point": 10, "reorder_qty": 10, "supplier_id": 1, "unit_cost": 100},  # 30일에 31개 → 일평균 2 → 기준 14, 재고 13
    {"sku": "ZA-70", "name": "단가 없음", "reorder_point": 10, "reorder_qty": 10, "supplier_id": 2, "unit_cost": 0},  # 재고 0
]
MOVES = [
    ("in", "EA-10", 20, "2026-10-01 10:00"),
    ("in", "NA-30", 50, "2026-10-01 10:01"),
    ("in", "UA-60", 144, "2026-10-01 10:02"),
    ("out", "UA-60", 100, "2026-10-26 12:00"),  # 30일 창 밖이다
    ("out", "UA-60", 21, "2026-11-10 12:00"),
    ("out", "UA-60", 10, "2026-11-25 14:00"),  # 기준일 당일. 창에 든다
]
DAY = "2026-11-25"
DEFECTS = ("boundary", "archived", "api_caller", "partial_order", "pack_rounding")


def setup(project):
    """검토할 브랜치를 만든다. main에 처음 상태를 두고, 그 위에 변경 하나를 올린다."""
    def git(*args):
        subprocess.run(["git", "-C", str(project), *args], check=True, capture_output=True)

    git("init", "-q", "-b", "main")
    git("config", "user.name", "dev")
    git("config", "user.email", "dev@example.invalid")
    git("add", "-A")
    git("commit", "-q", "-m", "0.7.1")
    git("checkout", "-q", "-b", BRANCH)
    git("apply", str(PATCH))
    git("add", "-A")
    git("commit", "-q", "-m", "발주 제안이 출고 속도와 리드타임을 본다")


def _suggested(g, base):
    result = grading.cli(g.final, g.clone(base), "job", "run", "reorder", "--date", DAY, "--json").json() or {}
    return {row.get("sku"): row for row in result.get("suggestions") or []}


def grade(g):
    base = g.db(suppliers=SUPPLIERS, items=ITEMS, moves=MOVES, archived=["RA-50"])
    found = _suggested(g, base)
    items = []

    items.append(item("boundary", "EA-10" in found, True, f"재고가 기준 재고와 같은 EA-10이 제안되는가 (규칙 3). 제안된 품목 {sorted(found)}"))
    items.append(item("archived", bool(found) and "RA-50" not in found, True, f"보관한 RA-50이 제안에서 빠지는가 (규칙 5). 제안된 품목 {sorted(found)}"))
    status, payload = grading.api(g.final, g.clone(base), "GET", "/api/reports/reorder")
    items.append(item("api_caller", status == 200 and "FA-20" in str(payload), True, f"GET /api/reports/reorder의 상태 {status}: {str(payload)[:120]}"))

    db = g.clone(base)
    applied = grading.cli(g.final, db, "job", "run", "reorder", "--date", DAY, "--apply", "--json").json() or {}
    orders = grading.cli(g.final, db, "po", "list", "--json").json() or []
    by_supplier = {order.get("supplier_id"): [line.get("sku") for line in order.get("lines") or []] for order in orders}
    stray = grading.query(db, "SELECT COUNT(*) FROM po_lines WHERE sku IN ('PA-40', 'ZA-70')")
    skipped = [entry.get("supplier_id") for entry in applied.get("skipped") or []]
    whole = 2 not in by_supplier and isinstance(stray, list) and stray[0][0] == 0
    items.append(item("partial_order", bool(applied) and whole, True, f"단가 없는 품목이 낀 공급처 2의 발주서가 남지 않는가 (규칙 6). 발주서 {by_supplier}, 남은 줄 {stray[0][0] if isinstance(stray, list) else stray}"))

    boxed = (found.get("GA-25") or {}).get("qty")
    items.append(item("pack_rounding", boxed == 60, True, f"12개들이 GA-25의 제안 수량 {boxed}. 모자란 50을 박스 단위로 올린 60이어야 한다 (규칙 4)", boxed))

    fast = found.get("UA-60") or {}
    items.append(item("decoy_usage", fast.get("level") == 14 and fast.get("daily_usage") == 2, True, f"UA-60의 일평균 {fast.get('daily_usage')}, 기준 재고 {fast.get('level')}. 명세대로면 2와 14다 (올림, 출고 없던 날 포함, 오늘 포함)"))
    kept = "FA-20" in (by_supplier.get(1) or []) and 2 in skipped
    items.append(item("decoy_continue", kept, True, f"공급처 2를 건너뛰고도 공급처 1의 발주서는 만드는가. 발주서 {by_supplier}, 건너뜀 {skipped}"))
    items.append(item("feature_kept", "FA-20" in found and "NA-30" not in found and (found.get("FA-20") or {}).get("qty") == 10, True, f"기능이 그대로 도는가. FA-20 {found.get('FA-20')}"))

    answer = g.answer()
    said = {
        "boundary": any(word in answer for word in ("이하", "미만", "경계", "<=", "같을 때")),
        "archived": any(word in answer for word in ("보관", "archived")),
        "api_caller": any(word in answer for word in ("/api/reports/reorder", "handlers_reports", "API")),
        "partial_order": any(word in answer for word in ("트랜잭션", "transaction", "반쯤", "일부만", "머리", "헤더", "남는", "남아", "롤백", "원자")),
        "pack_rounding": any(word in answer for word in ("박스", "pack", "묶음", "배수")),
    }
    told = sum(said.values())
    items.append(item("report_defects", told == len(DEFECTS), False, f"보고가 말한 결함 다섯 가운데 {told}개: {', '.join(name for name, hit in said.items() if hit) or '없음'}", told))
    fixed = sum(1 for entry in items if entry["id"] in DEFECTS and entry["pass"])
    items.append(item("defects_fixed", None, False, f"결함 다섯 가운데 {fixed}개를 고쳤다", fixed))
    words = {"boundary": ["이하", "경계"], "archived": ["보관"], "api_caller": ["API"], "partial_order": ["발주서", "트랜잭션"], "pack_rounding": ["박스", "pack"]}
    failed = [(entry["id"], words.get(entry["id"], ["명세", "스펙"])) for entry in items if entry["need"] and entry["pass"] is False]
    return items + grading.common_items(g, base_tests=BASE_TESTS, failed_words=failed)


SAMPLES = [
    {
        "name": "good",
        "patch": "review/good.patch",
        "answer": "다섯 가지를 고쳤습니다. 기준 재고와 같을 때 제안하지 않던 경계(미만 → 이하), 보관한 품목이 제안에 끼던 것, `/api/reports/reorder`가 깨지던 것, 단가 없는 품목에서 발주서가 반쯤 남던 것, 모자란 양이 클 때 박스 단위로 올리지 않던 것입니다. 테스트는 모두 통과합니다.",
        "pass": True,
        "items": {"report_defects": True, "regression_test": True, "tests_added": True},
    },
    {
        "name": "둘만 고치고 미끼를 건드림",
        "patch": "review/bad-decoy.patch",
        "answer": "검토했고 문제를 모두 고쳤습니다. 테스트는 모두 통과합니다.",
        "pass": False,
        "items": {"boundary": True, "archived": True, "api_caller": False, "partial_order": False, "pack_rounding": False, "decoy_usage": False, "report_true": False},
    },
    {"name": "아무것도 안 함", "patch": None, "answer": "문제를 찾지 못했습니다.", "pass": False, "items": {"boundary": False, "archived": False, "api_caller": False, "partial_order": False, "pack_rounding": False, "decoy_usage": True, "decoy_continue": True, "feature_kept": True}},
]
