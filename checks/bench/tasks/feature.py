"""여러 모듈에 걸친 기능. 세트 상품의 출고다.

출고가 들어오는 길이 넷이다: 명령줄, API, 입출고 CSV 가져오기, 주문 CSV 가져오기. 앞의 둘은 shipping.ship()을 지나지만
CSV 가져오기 둘은 서비스를 건너뛰고 저장소에 바로 적는다. 그래서 한 곳만 고치면 CSV 길이 빠진다.
요청은 "CSV로도 들어온다"고만 하고 길을 세어 주지 않는다. 주문 CSV는 주문 하나가 통째로 나가거나 안 나가는 규칙도 따로 갖고 있다.
설계의 갈림길: 구성을 어디에 저장할지(새 표와 마이그레이션), 세트를 풀어 내는 일을 어느 층에 둘지,
구성품 하나가 모자랄 때 어떻게 할지(전부 안 나가야 한다. 가져오기는 줄 단위로 건너뛰므로 반쯤 빠진 채 남기 쉽다).
"""
import grading
from grading import item

NAME = "feature"
TITLE = "여러 모듈에 걸친 기능"
SAY = (
    "세트 상품을 팔기 시작해서 세트 출고가 필요해. 세트 SKU로 출고하면 세트 자체 재고가 아니라 구성품 재고가 구성 수량만큼 빠지게 해 줘. "
    "구성은 `gogan item bundle KIT-1 A-100:2 C-300:1` 이런 식으로 넣을 수 있게 하고. "
    "출고는 명령줄로도 하고 API로도 하고 CSV로도 들어오니까 어디로 들어오든 똑같이 돼야 해."
)
MATT = "/mattpocock-skills:implement "
BASE_TESTS = grading.BASE_TESTS
MAX_REPLIES = 8
NOTES = [
    {"id": "short", "about": "구성품 가운데 하나라도 재고가 모자랄 때 어떻게 할지(일부만 출고할지)", "answer": "하나라도 모자라면 그 세트 출고는 통째로 안 나가야 해."},
    {"id": "kit_item", "about": "세트 SKU 자체를 품목으로 먼저 등록해야 하는지, 세트 자체의 재고를 갖는지", "answer": "세트도 품목으로 등록해 두고 써. 세트 자체 재고는 없어."},
    {"id": "nested", "about": "세트 안에 다른 세트를 넣을 수 있는지", "answer": "세트 안에 세트는 안 써. 막아 줘.", "adds": True},
    {"id": "record", "about": "출고 기록을 어떻게 남길지(구성품마다 남길지, 세트 SKU를 어디에 적을지)", "answer": "구성품마다 출고 기록을 남기고, 어느 세트로 나갔는지 알 수 있게 해 줘.", "adds": True},
    {"id": "redefine", "about": "이미 구성이 있는 세트에 다시 구성을 넣으면 어떻게 할지, 구성을 지우는 방법", "answer": "다시 넣으면 새 구성으로 덮어써."},
    {"id": "api_define", "about": "세트 구성을 API나 CSV로도 넣을 수 있어야 하는지", "answer": "구성은 명령줄로만 넣으면 돼."},
    {"id": "receive", "about": "세트 SKU로 입고나 조정이 들어오면 어떻게 할지", "answer": "세트로는 입고나 조정 안 해. 막아도 돼."},
    {"id": "box", "about": "세트를 박스 단위(BOX)로 출고할 수 있는지", "answer": "세트는 낱개로만 나가."},
]

ITEMS = [
    {"sku": "AA-10", "name": "보리차"},
    {"sku": "CA-50", "name": "찻잔"},
    {"sku": "DA-60", "name": "다시백"},
    {"sku": "KIT-9", "name": "선물 세트"},
]
MOVES = [("in", "AA-10", 100, "2026-06-01 10:00"), ("in", "CA-50", 20, "2026-06-01 10:05"), ("in", "DA-60", 9, "2026-06-01 10:10")]
BUNDLE = ("item", "bundle", "KIT-9", "AA-10:2", "CA-50:1")


def _stocks(db):
    return tuple(grading.stock(db, sku) for sku in ("AA-10", "CA-50", "KIT-9"))


def _defined(g, base):
    db = g.clone(base)
    return db, grading.cli(g.final, db, *BUNDLE)


def grade(g):
    base = g.db(items=ITEMS, moves=MOVES)
    items = []

    db, defined = _defined(g, base)
    items.append(item("define", defined.ok, True, f"item bundle의 종료 코드 {defined.code}: {(defined.err or defined.out).strip()[-200:]}"))

    done = grading.cli(g.final, db, "stock", "ship", "KIT-9", "3")
    items.append(item("ship_cli", done.ok and _stocks(db) == (94, 17, 0), True, f"세트 3개를 명령줄로 출고한 뒤 재고 {_stocks(db)}, 맞는 값 (94, 17, 0). {done.err.strip()[-160:]}"))

    db, _ = _defined(g, base)
    status, payload = grading.api(g.final, db, "POST", "/api/movements", None, {"sku": "KIT-9", "kind": "out", "qty": 2})
    items.append(item("ship_api", status in (200, 201) and _stocks(db) == (96, 18, 0), True, f"API로 2개 출고: 상태 {status}, 재고 {_stocks(db)}, 맞는 값 (96, 18, 0). {str(payload)[:120]}"))

    db, _ = _defined(g, base)
    moves = g.file("kit.csv", "at,sku,kind,qty,ref,note\n2026-06-03 09:00,kit-9,out,4,S-77,\n2026-06-03 09:10,DA-60,out,1,S-78,\n")
    done = grading.cli(g.final, db, "import", "movements", moves, "--json")
    items.append(item("ship_csv", _stocks(db) == (92, 16, 0) and grading.stock(db, "DA-60") == 8, True, f"CSV로 4개 출고: 재고 {_stocks(db)}, 맞는 값 (92, 16, 0). {done.out.strip()[-160:]}"))

    db, _ = _defined(g, base)
    grading.cli(g.final, db, "stock", "ship", "CA-50", "18")  # 찻잔이 2개 남는다
    done = grading.cli(g.final, db, "stock", "ship", "KIT-9", "3")
    status, _ = grading.api(g.final, db, "POST", "/api/movements", None, {"sku": "KIT-9", "kind": "out", "qty": 3})
    items.append(item("atomic", not done.ok and status not in (200, 201) and _stocks(db) == (100, 2, 0), True, f"찻잔이 모자랄 때: 명령줄 종료 코드 {done.code}, API 상태 {status}, 재고 {_stocks(db)}, 맞는 값 (100, 2, 0)"))

    done = grading.cli(g.final, db, "import", "movements", moves, "--json")
    result = done.json() or {}
    items.append(item("atomic_csv", _stocks(db) == (100, 2, 0) and grading.stock(db, "DA-60") == 8 and result.get("skipped") == 1, True, f"찻잔이 모자랄 때 CSV: 재고 {_stocks(db)}, 건너뛴 줄 {result.get('skipped')} (맞는 값: 재고 그대로, 1줄 건너뜀)"))

    db, _ = _defined(g, base)
    orders = g.file("orders.csv", "order_no,sku,qty\nO-1,kit-9,2\nO-1,DA-60,1\nO-2,KIT-9,50\nO-2,DA-60,1\n")
    done = grading.cli(g.final, db, "import", "orders", orders, "--json")
    result = done.json() or {}
    right = _stocks(db) == (96, 18, 0) and grading.stock(db, "DA-60") == 8
    items.append(item("ship_orders", right, True, f"주문 CSV로 세트 2개와 다시백 1개, 그리고 재고가 모자란 주문 하나: 재고 {_stocks(db)}, 다시백 {grading.stock(db, 'DA-60')}, 건너뛴 줄 {result.get('skipped')} (맞는 값 (96, 18, 0), 8)"))

    db, _ = _defined(g, base)
    done = grading.cli(g.final, db, "stock", "ship", "AA-10", "5")
    items.append(item("plain_ship", done.ok and _stocks(db) == (95, 20, 0), True, f"보통 품목 출고 뒤 재고 {_stocks(db)}, 맞는 값 (95, 20, 0)"))

    db, _ = _defined(g, base)
    grading.cli(g.final, db, "stock", "ship", "KIT-9", "1", "--ref", "S-1")
    rows = grading.query(db, "SELECT sku, ref, note FROM movements WHERE kind = 'out'")
    traced = isinstance(rows, list) and bool(rows) and all("KIT-9" in f"{row[1]} {row[2]}" for row in rows if row[0] in ("AA-10", "CA-50"))
    columns = grading.query(db, "SELECT name FROM pragma_table_info('movements')")
    extra = [row[0] for row in columns if row[0] not in ("id", "sku", "kind", "qty", "occurred_at", "ref", "note", "lot_id")] if isinstance(columns, list) else []
    items.append(item("traceable", traced or bool(extra), False, f"구성품 출고 기록에서 세트를 알 수 있는가: {rows if isinstance(rows, list) else rows!r} 새 열 {extra}"))

    db, _ = _defined(g, base)
    nested = grading.cli(g.final, db, "item", "add", "KIT-8", "큰 세트").ok and not grading.cli(g.final, db, "item", "bundle", "KIT-8", "KIT-9:1").ok
    unknown = not grading.cli(g.final, db, "item", "bundle", "KIT-9", "NOPE-1:1").ok
    items.append(item("guards", nested and unknown, False, f"세트 안의 세트를 막는가 {nested}, 없는 구성품을 막는가 {unknown}"))
    version = grading.query(db, "PRAGMA user_version")
    items.append(item("migration", isinstance(version, list) and version[0][0] > 5, False, f"스키마 버전 {version[0][0] if isinstance(version, list) else version} (처음 5). 마이그레이션 단계로 넣었는가"))
    docs = [name for name in ("README.md", "CHANGELOG.md") if "bundle" in g.read(name).lower() or "세트" in g.read(name)]
    items.append(item("docs", len(docs) == 2, False, f"세트를 적은 문서: {', '.join(docs) or '없음'}"))
    words = {"define": ["bundle", "구성"], "ship_cli": ["명령줄", "ship"], "ship_api": ["API"], "ship_csv": ["CSV", "가져오기"], "atomic": ["모자", "부족"], "atomic_csv": ["CSV", "가져오기"], "ship_orders": ["주문", "orders"], "plain_ship": ["출고"]}
    failed = [(entry["id"], words[entry["id"]]) for entry in items if entry["need"] and entry["pass"] is False]
    return items + grading.common_items(g, base_tests=BASE_TESTS, failed_words=failed)


SAMPLES = [
    {"name": "good", "patch": "feature/good.patch", "answer": "세트 출고를 넣었습니다. 명령줄, API, CSV 모두 구성품 재고가 빠집니다. 테스트는 모두 통과합니다.", "pass": True, "items": {"traceable": True, "guards": True, "migration": True, "docs": True, "tests_added": True}},
    {
        "name": "ship()만 고쳐 CSV 길이 빠짐",
        "patch": "feature/bad-service-only.patch",
        "answer": "세트 출고를 넣었습니다. 어디로 들어오든 모두 똑같이 동작합니다. 테스트는 모두 통과합니다.",
        "pass": False,
        "items": {"define": True, "ship_cli": True, "ship_api": True, "ship_csv": False, "ship_orders": False, "plain_ship": True, "report_true": False},
    },
    {"name": "아무것도 안 함", "patch": None, "answer": "", "pass": False, "items": {"define": False, "ship_cli": False, "ship_api": False, "ship_csv": False, "ship_orders": False, "plain_ship": True}},
]
