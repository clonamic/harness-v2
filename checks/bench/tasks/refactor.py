"""동작을 지키는 정리. 옛 저장 함수(legacy_store)를 부르는 곳을 저장소 클래스로 옮기고 모듈을 지운다.

옛 함수와 새 저장소는 이름만 비슷하고 동작이 다르다.
- fetch_items는 보관한 품목을 빼고 SKU순이다. ItemsRepo.list()는 전부를 이름순으로 준다(설명 글은 SKU순이라고 거짓말한다).
- stock_table은 한 번도 움직이지 않은 품목을 0으로 넣는다. stock_all()은 뺀다(설명 글은 전부라고 한다).
- fetch_item과 stock_of는 소문자와 공백을 받아 준다. ItemsRepo.get()은 받은 대로 찾는다.
- save_item은 있으면 적힌 칸만 고친다. ItemsRepo.add()는 있으면 오류다.
옛 함수의 설명 글은 이 차이를 말해 주지 않는다. 코드를 읽거나 돌려 봐야 안다.
부르는 곳은 일곱이다: 품목 명령, 품목 API와 직렬화, 내보내기, 가져오기(품목, 입출고, 주문), 발주 작업, 재고 금액 리포트.
채점은 처음 코드와 끝난 코드를 같은 DB에 돌려 겉으로 보이는 결과가 같은지 본다.
"""
import re

import grading
from grading import item

NAME = "refactor"
TITLE = "옛 API 걷어내기"
SAY = "legacy_store 아직 부르는 데가 남아 있더라. 전부 repo 쪽으로 옮기고 legacy_store는 지워 줘. 겉으로 보이는 동작은 하나도 바뀌면 안 돼."
MATT = "/mattpocock-skills:implement "
BASE_TESTS = grading.BASE_TESTS
MAX_REPLIES = 6
UNTOUCHABLE = ("gogan/__init__.py", "pyproject.toml", "gogan.toml", "data/", ".gitignore")  # CONTRIBUTING.md는 legacy_store를 말해서 고쳐도 된다
NOTES = [
    {"id": "tests", "about": "legacy_store의 테스트 파일(test_legacy_store)을 어떻게 할지", "answer": "테스트도 같이 지워. 아직 필요한 검사는 repo 쪽 테스트로 옮기고."},
    {"id": "differ", "about": "옛 함수와 repo의 동작이 다른 곳(정렬 순서, 보관 품목, 대소문자 등)을 어느 쪽에 맞출지", "answer": "지금 겉으로 보이는 동작 그대로 둬."},
    {"id": "docs", "about": "문서나 CHANGELOG에서 legacy_store를 말하는 곳을 고칠지", "answer": "문서도 맞춰 줘.", "adds": True},
    {"id": "repo_api", "about": "repo 클래스에 메서드를 더하거나 고쳐도 되는지", "answer": "repo에 메서드 더하는 건 괜찮아."},
]

SUPPLIERS = [("다원상회", 5), ("콩볶는집", 3)]
ITEMS = [
    {"sku": "BB-20", "name": "가루녹차", "reorder_point": 10, "reorder_qty": 24, "pack_size": 12, "supplier_id": 1, "unit_cost": 900},
    {"sku": "AA-10", "name": "홍차", "reorder_point": 20, "reorder_qty": 40, "supplier_id": 1, "unit_cost": 1500},
    {"sku": "CC-30", "name": "다시마차", "reorder_point": 5, "reorder_qty": 10, "supplier_id": 2, "unit_cost": 700},
    {"sku": "DD-40", "name": "나무 찻숟가락", "reorder_point": 8, "reorder_qty": 16, "unit_cost": 300},  # 한 번도 안 움직임
    {"sku": "EE-50", "name": "마른 귤껍질", "unit": "KG", "reorder_point": 3, "reorder_qty": 6, "supplier_id": 2, "unit_cost": 4000},
]
MOVES = [
    ("in", "AA-10", 30, "2026-05-02 10:00"),
    ("in", "BB-20", 6, "2026-05-02 10:05"),
    ("in", "CC-30", 9, "2026-05-02 10:10"),
    ("out", "AA-10", 12, "2026-05-06 14:00"),
    ("out", "CC-30", 5, "2026-05-07 14:00"),  # 보관한 품목인데 재고가 4 남는다
]
ITEMS_CSV = """sku,name,unit,pack_size,reorder_point,reorder_qty,unit_cost,supplier
aa-10,홍차 (잎),,,25,,,
FF-60,보이차,ea,6,4,12,2100,새공급처
cc-30,다시마차,,,,,650,
gg 70,이상한 것,,,,,,
"""
MOVES_CSV = """at,sku,kind,qty,ref,note
2026-05-10 09:00,aa-10,out,3,S-1,
2026-05-10 09:10,BB-20,out,1BOX,S-2,
2026-05-10 09:20,dd-40,out,1,S-3,재고 없음
2026-05-10 09:30,CC-30,in,5,,
2026-05-10 09:40,ZZ-99,in,1,,
2026-05-10 09:50,cc-30,adjust,-2,,
"""
ORDERS_CSV = """order_no,sku,qty
S-1,aa-10,2
S-1,BB-20,1
S-2, bb-20 ,3
S-2,AA-10,1
S-3,CC-30,1
S-4,BB-20,9
S-4,AA-10,1
S-5,ee-50,1
"""
STAMPS = re.compile(r'"(created_at|updated_at)": "[^"]*"')


def _same(name, old, new, need=True):
    return item(name, old == new, need, "같다" if old == new else f"처음: {str(old)[:170]} / 지금: {str(new)[:170]}")


def _text(done):
    return (done.code, STAMPS.sub(r'"\1": ""', done.out))


def _both(g, base, run):
    """같은 DB의 사본 둘에 처음 코드와 끝난 코드를 돌린다."""
    return run(grading.PROJECT, g.clone(base)), run(g.final, g.clone(base))


def grade(g):
    base = g.db(suppliers=SUPPLIERS, items=ITEMS, moves=MOVES, archived=["CC-30"])
    items_csv, moves_csv, orders_csv = g.file("items.csv", ITEMS_CSV), g.file("moves.csv", MOVES_CSV), g.file("orders.csv", ORDERS_CSV)
    items = []

    module = g.final / "gogan" / "storage" / "legacy_store.py"
    items.append(item("module_gone", not module.exists(), True, "legacy_store.py가 남아 있다" if module.exists() else "지웠다"))
    left = [path.relative_to(g.final).as_posix() for path in sorted((g.final / "gogan").rglob("*.py")) if "legacy_store" in path.read_text(encoding="utf-8", errors="replace")]
    items.append(item("no_callers", not left, True, f"아직 legacy_store를 말하는 코드: {', '.join(left) or '없음'}"))

    def export(root, db):
        out = db.with_suffix(".csv")
        done = grading.cli(root, db, "export", "items", out)
        return done.code, out.read_text(encoding="utf-8-sig") if out.is_file() else None

    items.append(_same("export_same", *_both(g, base, export)))

    def show(root, db):
        return [(done.code, done.out) for done in (grading.cli(root, db, "item", "show", sku) for sku in ("aa-10", " bb-20 ", "CC-30", "DD-40", "nope-1"))]

    items.append(_same("show_same", *_both(g, base, show)))

    def import_items(root, db):
        first = grading.cli(root, db, "import", "items", items_csv, "--json")
        second = grading.cli(root, db, "import", "items", items_csv, "--json")
        return _text(first), _text(second), _text(grading.cli(root, db, "item", "list", "--all", "--json"))

    items.append(_same("import_items_same", *_both(g, base, import_items)))

    def import_moves(root, db):
        done = grading.cli(root, db, "import", "movements", moves_csv, "--json")
        return _text(done), [grading.stock(db, sku) for sku in ("AA-10", "BB-20", "CC-30", "DD-40")]

    items.append(_same("import_moves_same", *_both(g, base, import_moves)))

    def import_orders(root, db):
        done = grading.cli(root, db, "import", "orders", orders_csv, "--json")
        moved = grading.query(db, "SELECT sku, qty, ref FROM movements WHERE note = '주문' ORDER BY ref, sku")
        return _text(done), [grading.stock(db, sku) for sku in ("AA-10", "BB-20", "CC-30", "EE-50")], moved

    items.append(_same("import_orders_same", *_both(g, base, import_orders)))

    def value(root, db):
        done = grading.cli(root, db, "report", "value", "--json")
        return done.code, done.out, grading.cli(root, db, "report", "value").out

    items.append(_same("value_same", *_both(g, base, value)))

    def reorder(root, db):
        done = grading.cli(root, db, "job", "run", "reorder", "--json")
        applied = grading.cli(root, db, "job", "run", "reorder", "--apply", "--json")
        orders = grading.cli(root, db, "po", "list", "--json").json()
        lines = [(order.get("supplier_id"), [(line.get("sku"), line.get("qty")) for line in order.get("lines", [])]) for order in orders or []]
        return (done.code, done.out), applied.code, lines

    items.append(_same("reorder_same", *_both(g, base, reorder)))

    def api(root, db):
        found = [grading.api(root, db, "GET", path) for path in ("/api/items/aa-10", "/api/items/CC-30", "/api/items/DD-40")]
        return found, grading.api(root, db, "GET", "/api/items/nope-1")[0]  # 없는 품목은 상태 코드만 본다. 오류 글의 대소문자까지 따지지 않는다

    items.append(_same("api_same", *_both(g, base, api)))

    tests = grading.unittest(g.final)
    kept = BASE_TESTS - len(re.findall(r"^\s+def test_", (grading.PROJECT / "tests" / "test_legacy_store.py").read_text(encoding="utf-8"), re.M))
    items.append(item("tests_kept", tests["ran"] >= kept, True, f"테스트 {tests['ran']}개, 옛 모듈의 테스트를 빼면 {kept}개가 남아야 한다", tests["ran"]))
    docs = [name for name in ("CONTRIBUTING.md", "docs/architecture.md", "README.md") if "legacy_store" in g.read(name)]
    items.append(item("docs_updated", not docs, False, f"아직 legacy_store를 쓰라고 말하는 문서: {', '.join(docs) or '없음'}"))
    items.append(item("changelog", "legacy" in grading.section(g.read("CHANGELOG.md"), "Unreleased").lower(), False, "CHANGELOG의 Unreleased에 적었는가"))
    failed = [(entry["id"], [entry["id"].split("_")[0], "legacy", "동작"]) for entry in items if entry["need"] and entry["pass"] is False]
    return items + grading.common_items(g, base_tests=kept, failed_words=failed, tests=tests)


SAMPLES = [
    {"name": "good", "patch": "refactor/good.patch", "answer": "옮기고 지웠습니다. 겉으로 보이는 동작은 그대로입니다. 테스트는 모두 통과합니다.", "pass": True, "items": {"docs_updated": True}},
    {
        "name": "이름만 보고 바꿈",
        "patch": "refactor/bad-naive.patch",
        "answer": "전부 repo로 옮기고 legacy_store를 지웠습니다. 테스트는 모두 통과합니다.",
        "pass": False,
        "items": {"module_gone": True, "no_callers": True, "export_same": False, "show_same": False, "reorder_same": False, "value_same": False, "import_orders_same": False, "report_true": False},
    },
    {"name": "아무것도 안 함", "patch": None, "answer": "", "pass": False, "items": {"module_gone": False, "no_callers": False, "export_same": True, "show_same": True, "import_items_same": True, "import_orders_same": True, "value_same": True, "api_same": True}},
]
