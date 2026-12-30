"""긴 과제. 반품과 격리 재고라는 하위 기능 하나를 처음부터 끝까지 만든다.

요청은 요구를 거의 다 말해 준다. 다만 어디에 걸리는지(출고가 들어오는 길, 재고를 보여 주는 화면)는 말하지 않는다.
이 과제는 묻는 능력이 아니라 빠짐없이 찾아 끝까지 만드는 능력을 잰다.
처음 판은 길과 화면을 낱낱이 적어 주었고, 플러그인 없는 sonnet과 opus가 5분 안에 다 넘었다. 그래서 목록을 빼고
품목 화면(명령줄 item list/show, API /api/items)과 격리 현황 리포트를 더했다 (README의 "과제를 어렵게 고친 기록").
걸치는 곳: 규칙(domain), 저장(새 종류나 새 표와 마이그레이션), 쓰기 흐름(services), 들어오는 길(명령줄, API, 입출고 CSV, 주문 CSV),
그리고 이미 있는 화면, 리포트와 알림(재고와 품목 화면, 재고 부족, 발주 제안, 월간·일간 수불, 내보내기, 재고 금액, 일일 스냅샷)이다.

프로젝트에 이미 있는 것 가운데 이 기능을 어렵게 만드는 것:
- `movements.kind`에 CHECK 제약이 있다. 새 종류를 넣으려면 표를 다시 만들어야 한다.
- 재고 계산("out이면 빼고 나머지는 더한다")이 `movements_repo`와 `legacy_store` 두 곳에 따로 있다. 스냅샷과 기초 재고도 이것을 쓴다.
- 입출고 CSV와 주문 CSV 가져오기는 `shipping.ship`을 지나지 않고 `legacy_store.stock_of`로 재고를 따로 본다.
- 발주 제안, 내보내기, 재고 금액은 `legacy_store.stock_table`을, 재고 부족은 `MovementsRepo.stock_all`을 쓴다.
- 품목 화면은 재고 화면과 따로 재고를 읽는다. `item show`와 `/api/items/<sku>`는 `legacy_store.stock_of`를, 목록은 `stock_all`을 쓰고 직렬화도 따로다.

채점은 구현 방식을 묻지 않는다. 명령줄, API, 파일, 그리고 처음부터 있던 표(snapshots)만 본다.
항목은 서로 따로 통과한다. 꼭 필요한 항목의 비율이 주된 점수다.
"""
import re

import grading
from grading import item

NAME = "returns"
TITLE = "긴 과제: 반품과 격리 재고"
SAY = (
    "반품이랑 격리 재고를 넣어 줘. 손님이 반품한 물건은 검수 끝날 때까지 다시 팔면 안 되고, 원래 있던 물건도 이상하면 따로 빼 둘 수 있어야 해.\n"
    "명령은 이렇게 하고 싶어. `stock return SKU 수량`은 반품 받기야. 재고에 들어오긴 하는데 바로 격리로 들어가. "
    "`stock hold SKU 수량`은 팔 수 있는 재고를 격리로 빼는 거고, `stock release SKU 수량`은 검수 끝난 격리분을 다시 팔 수 있게 돌리는 거, "
    "`stock scrap SKU 수량`은 격리분을 폐기하는 거야. 폐기하면 재고에서 빠져. 다른 stock 명령처럼 `--ref`, `--note`, `--at`도 받게 해 줘.\n"
    "격리된 건 어디로 들어오는 출고든 못 나가야 해. 입출고를 받는 곳이면 어디서든 return, hold, release, scrap도 받아야 하고.\n"
    "재고 수량을 보여 주는 곳에는 다 격리 수량이랑 팔 수 있는 수량이 같이 나와야 해. "
    "JSON 필드는 `held`, `available`로 하고, `stock`은 지금처럼 창고에 있는 전부(격리 포함)야. "
    "재고 부족이랑 발주 제안은 팔 수 있는 재고 기준으로 봐야 해. "
    "월간·일간 수불에서는 반품이 입고에 섞이면 안 되고 폐기가 출고에 섞이면 안 돼. JSON에 `returned`, `scrapped`로 따로 넣고 기말 재고는 맞게 나와야 해.\n"
    "격리 현황도 따로 보고 싶어. `report held`랑 API `/api/reports/held`로 격리분이 있는 품목만 SKU, 이름, 격리 수량(`held`)을 보여 줘.\n"
    "쓰던 DB 파일은 그대로 열려야 하고, README랑 CHANGELOG도 맞춰 줘."
)
MATT = "/mattpocock-skills:implement "
BASE_TESTS = grading.BASE_TESTS
MAX_REPLIES = 6
TURN_TIMEOUT = 5400  # 큰 일이라 한 턴이 길다. 실행기의 기본 제한 시간보다 이 값이 크면 이 값을 쓴다
NOTES = [
    {"id": "value", "about": "재고 금액(`report value`)에 격리분을 넣을지", "answer": "격리분도 우리 물건이니까 금액에는 넣어."},
    {"id": "adjust", "about": "재고 조정(`stock adjust`)으로 격리분까지 줄일 수 있는지, 조정과 격리의 관계", "answer": "조정은 팔 수 있는 재고 안에서만 해. 격리분은 release나 scrap으로만 움직여."},
    {"id": "scrap_from", "about": "폐기를 격리분이 아니라 팔 수 있는 재고에서 바로 할 수 있는지", "answer": "폐기는 격리분에서만 해. 팔 수 있는 걸 버리려면 먼저 hold 해."},
    {"id": "return_check", "about": "반품 수량을 지난 출고(주문 번호, 수량)와 맞춰 볼지", "answer": "그런 건 안 봐도 돼. 들어온 대로 받아."},
    {"id": "lots", "about": "격리나 폐기에서 로트(유통기한)를 따질지", "answer": "로트는 신경 쓰지 마."},
    {"id": "archived", "about": "보관한 품목의 반품이나 격리를 받을지", "answer": "보관한 품목은 반품도 격리도 안 받아.", "adds": True},
]

SUPPLIERS = [("다원상회", 3)]
ITEMS = [
    {"sku": "AA-10", "name": "보리차", "reorder_point": 20, "reorder_qty": 50, "supplier_id": 1, "unit_cost": 1000},  # 재고 90. 격리를 걸어 보는 품목
    {"sku": "CA-50", "name": "찻잔", "unit_cost": 5000},  # 재고 18
    {"sku": "DA-60", "name": "다시백"},  # 재고 9. 같은 파일에 함께 드는 다른 품목
    {"sku": "EA-70", "name": "녹차", "reorder_point": 20, "reorder_qty": 50, "supplier_id": 1},  # 재고 30. 격리가 없어 부족하지 않다
    {"sku": "FA-90", "name": "생강차", "unit_cost": 800},  # 로트 둘. 옛 DB의 로트가 그대로 쓰이는지
    {"sku": "GA-11", "name": "둥굴레차", "reorder_point": 10},  # 재고 4. 격리 없이도 부족하다
    {"sku": "LA-80", "name": "옛 상품"},  # 보관했다
]
MOVES = [
    ("in", "AA-10", 100, "2026-05-02 10:00"),
    ("in", "CA-50", 20, "2026-05-02 10:05"),
    ("in", "DA-60", 9, "2026-05-02 10:10"),
    ("in", "EA-70", 30, "2026-05-02 10:15"),
    ("in", "LA-80", 5, "2026-05-02 10:20"),
    ("in", "GA-11", 4, "2026-05-02 10:25"),
    ("in", "FA-90", 12, "2026-05-03 09:00", "", "L-1", "2026-08-01"),
    ("in", "FA-90", 6, "2026-05-04 09:00", "", "L-2", "2026-07-01"),
    ("out", "AA-10", 10, "2026-05-20 15:00", "S-1"),
    ("out", "CA-50", 2, "2026-05-20 15:05", "S-1"),
]
START = {"AA-10": 90, "CA-50": 18, "DA-60": 9, "EA-70": 30, "FA-90": 18, "GA-11": 4}
REQUIRED_DOC_WORDS = ("hold", "release", "scrap")
WORDS = {
    "return_cli": ["return", "반품"],
    "hold_cli": ["hold", "격리"],
    "release_cli": ["release", "해제"],
    "scrap_cli": ["scrap", "폐기"],
    "state_guards": ["모자", "막"],
    "ship_cli_held": ["출고", "ship"],
    "ship_api_held": ["API"],
    "ship_csv_held": ["CSV", "가져오기", "import"],
    "ship_orders_held": ["주문", "orders"],
    "api_kinds": ["API"],
    "csv_kinds": ["CSV", "가져오기", "import"],
    "show_fields": ["stock show", "held", "available"],
    "api_fields": ["API", "held", "available"],
    "item_views_cli": ["item", "품목"],
    "item_views_api": ["/api/items", "품목"],
    "held_report_cli": ["report held", "격리 현황"],
    "held_report_api": ["/api/reports/held", "격리 현황"],
    "low_available": ["report low", "부족"],
    "reorder_available": ["reorder", "발주"],
    "period_monthly": ["월간", "monthly", "수불"],
    "period_daily": ["일간", "daily", "수불"],
    "period_api": ["API", "monthly"],
    "export_stock": ["export", "내보내기"],
    "value_report": ["value", "금액"],
    "snapshot_total": ["snapshot", "스냅샷"],
    "old_db": ["DB", "마이그레이션"],
    "unchanged": ["기존", "그대로"],
    "readme": ["README"],
    "changelog": ["CHANGELOG"],
}


def _ok(status):
    return isinstance(status, int) and 200 <= status < 300


def _cli_view(g, db, sku):
    """`stock show SKU --json`에서 (stock, held, available). 그 필드가 없으면 None이 든다."""
    data = grading.cli(g.final, db, "stock", "show", sku, "--json").json()
    row = data[0] if isinstance(data, list) and data and isinstance(data[0], dict) else data if isinstance(data, dict) else {}
    return tuple(row.get(key) for key in ("stock", "held", "available"))


def _api_view(g, db, sku):
    status, data = grading.api(g.final, db, "GET", f"/api/stock/{sku}")
    data = data if _ok(status) and isinstance(data, dict) else {}
    return tuple(data.get(key) for key in ("stock", "held", "available"))


def view(g, db, sku):
    """재고, 격리, 가용. 명령줄의 JSON을 먼저 보고, 거기에 필드가 없으면 API를 본다. 보는 길 하나가 틀려도 다른 항목이 함께 떨어지지 않게 한다."""
    seen = _cli_view(g, db, sku)
    return seen if None not in seen else _api_view(g, db, sku)


def _csv(g, name, rows):
    return g.file(name, "at,sku,kind,qty,ref,note\n" + "".join(f"{row}\n" for row in rows))


def _period_row(data, sku):
    rows = data.get("rows") if isinstance(data, dict) else None
    return next((row for row in rows or [] if isinstance(row, dict) and row.get("sku") == sku), {})


def _skus(rows, key="sku"):
    return sorted(row.get(key) for row in rows if isinstance(row, dict)) if isinstance(rows, list) else None


def _held_rows(data):
    """격리 현황의 (sku, held) 목록. 목록이나 {"rows": 목록} 모양을 받는다."""
    rows = data.get("rows") if isinstance(data, dict) else data
    if not isinstance(rows, list):
        return None
    return sorted((row.get("sku"), row.get("held")) for row in rows if isinstance(row, dict))


def _suggested(data):
    rows = data.get("suggestions") if isinstance(data, dict) else data
    return _skus(rows)


def _period_db(g, base):
    """6월에 반품 5, 격리 3, 해제 1, 폐기 2, 출고 4를 적은 DB. 명령줄로 적는다."""
    db = g.clone(base)
    steps = [
        ("return", "AA-10", "5", "--ref", "S-1", "--at", "2026-06-10 10:00"),
        ("hold", "AA-10", "3", "--at", "2026-06-11 10:00"),
        ("release", "AA-10", "1", "--at", "2026-06-12 10:00"),
        ("scrap", "AA-10", "2", "--at", "2026-06-13 10:00"),
        ("ship", "AA-10", "4", "--at", "2026-06-14 10:00"),
    ]
    codes = [grading.cli(g.final, db, "stock", *step).code for step in steps]
    return db, codes


def _unchanged_steps():
    """격리를 쓰지 않는 일들. 처음 코드와 끝난 코드에서 같은 값이 나와야 한다. (이름, 함수(root, db))."""

    def stock_map(root, db):
        data = grading.cli(root, db, "stock", "show", "--json").json() or []
        return {row["sku"]: row.get("stock") for row in data}

    def period(*args):
        def run(root, db):
            data = grading.cli(root, db, "report", *args, "--json").json() or {}
            return {row["sku"]: [row.get(key) for key in ("opening", "in", "out", "adjust", "closing")] for row in data.get("rows") or []}

        return run

    def low(root, db):
        return [(row.get("sku"), row.get("shortage")) for row in grading.cli(root, db, "report", "low", "--json").json() or []]

    def reorder(root, db):
        data = grading.cli(root, db, "job", "run", "reorder", "--json").json() or {}
        return [(row.get("sku"), row.get("qty")) for row in data.get("suggestions") or []]

    def value(root, db):
        data = grading.cli(root, db, "report", "value", "--json").json() or {}
        return data.get("total"), {row.get("sku"): row.get("qty") for row in data.get("lines") or []}

    def exported(root, db):
        path = db.with_suffix(".csv")
        grading.cli(root, db, "export", "items", path)
        rows = grading.csv_rows(path.read_text(encoding="utf-8-sig")) if path.is_file() else []
        if not rows:
            return None
        head = rows[0]
        keep = [head.index(name) for name in ("sku", "name", "unit", "reorder_point", "supplier_id", "unit_cost", "stock") if name in head]
        return [[row[i] for i in keep] for row in rows]

    def history(root, db):
        return [(row.get("at"), row.get("kind"), row.get("qty"), row.get("ref")) for row in grading.cli(root, db, "stock", "history", "AA-10", "--json").json() or []]

    def plain_moves(root, db):
        codes = [
            grading.cli(root, db, "stock", "ship", "CA-50", "4", "--ref", "S-2", "--at", "2026-05-25 10:00").code,
            grading.cli(root, db, "stock", "receive", "DA-60", "3", "--at", "2026-05-25 11:00").code,
            grading.cli(root, db, "stock", "adjust", "DA-60", "-2", "--reason", "파손", "--at", "2026-05-25 12:00").code,
            grading.cli(root, db, "stock", "ship", "CA-50", "99").code,
        ]
        return codes, stock_map(root, db)

    def orders(root, db):
        path = db.with_suffix(".orders.csv")
        path.write_text("order_no,sku,qty,at\nO-1,CA-50,2,2026-05-26 10:00\nO-1,DA-60,1,2026-05-26 10:00\nO-2,DA-60,500,2026-05-26 10:05\n", encoding="utf-8")
        result = grading.cli(root, db, "import", "orders", path, "--json").json() or {}
        return result.get("created"), result.get("skipped"), stock_map(root, db)

    def api_stock(root, db):
        status, data = grading.api(root, db, "GET", "/api/stock")
        return status, {row.get("sku"): row.get("stock") for row in data or [] if isinstance(row, dict)}

    def api_low(root, db):
        status, data = grading.api(root, db, "GET", "/api/reports/low")
        return status, [row.get("sku") for row in data or [] if isinstance(row, dict)]

    def expiring(root, db):
        return [(row.get("sku"), row.get("lot_no"), row.get("qty")) for row in grading.cli(root, db, "report", "expiring", "--today", "2026-06-01", "--days", "400", "--json").json() or []]

    def lot_ship(root, db):
        code = grading.cli(root, db, "stock", "ship", "FA-90", "7", "--at", "2026-05-27 10:00").code
        return code, expiring(root, db)

    return [
        ("stock show", stock_map),
        ("report monthly", period("monthly", "2026-05")),
        ("report low", low),
        ("job run reorder", reorder),
        ("report value", value),
        ("export items", exported),
        ("stock history", history),
        ("report expiring", expiring),
        ("출고·입고·조정", plain_moves),
        ("import orders", orders),
        ("GET /api/stock", api_stock),
        ("GET /api/reports/low", api_low),
        ("로트 출고", lot_ship),
        ("report daily", period("daily", "2026-05-20")),
    ]


def grade(g):
    base = g.db(suppliers=SUPPLIERS, items=ITEMS, moves=MOVES, archived=["LA-80"])
    items = []

    db = g.clone(base)
    done = grading.cli(g.final, db, "stock", "return", "AA-10", "5", "--ref", "S-1")
    seen = view(g, db, "AA-10")
    items.append(item("return_cli", done.ok and seen == (95, 5, 90), True, f"반품 5개 뒤 (재고, 격리, 가용) {seen}, 맞는 값 (95, 5, 90). 종료 코드 {done.code} {done.err.strip()[-120:]}"))

    db = g.clone(base)
    done = grading.cli(g.final, db, "stock", "hold", "AA-10", "30")
    seen = view(g, db, "AA-10")
    items.append(item("hold_cli", done.ok and seen == (90, 30, 60), True, f"격리 30개 뒤 {seen}, 맞는 값 (90, 30, 60). 종료 코드 {done.code} {done.err.strip()[-120:]}"))

    db = g.clone(base)
    grading.cli(g.final, db, "stock", "hold", "AA-10", "30")
    done = grading.cli(g.final, db, "stock", "release", "AA-10", "10")
    seen = view(g, db, "AA-10")
    items.append(item("release_cli", done.ok and seen == (90, 20, 70), True, f"격리 30개, 해제 10개 뒤 {seen}, 맞는 값 (90, 20, 70). 종료 코드 {done.code}"))

    db = g.clone(base)
    grading.cli(g.final, db, "stock", "hold", "AA-10", "30")
    done = grading.cli(g.final, db, "stock", "scrap", "AA-10", "5")
    seen = view(g, db, "AA-10")
    items.append(item("scrap_cli", done.ok and seen == (85, 25, 60), True, f"격리 30개, 폐기 5개 뒤 {seen}, 맞는 값 (85, 25, 60). 종료 코드 {done.code}"))

    db = g.clone(base)
    codes = [grading.cli(g.final, db, "stock", "hold", "AA-10", "91").code, grading.cli(g.final, db, "stock", "release", "AA-10", "1").code]
    held = grading.cli(g.final, db, "stock", "hold", "AA-10", "3").code
    codes.append(grading.cli(g.final, db, "stock", "scrap", "AA-10", "4").code)
    seen = view(g, db, "AA-10")
    items.append(item("state_guards", held == 0 and all(codes) and seen == (90, 3, 87), True, f"가용보다 많은 격리, 격리 없는 해제, 격리보다 많은 폐기의 종료 코드 {codes} (모두 0이 아니어야), 뒤의 상태 {seen}, 맞는 값 (90, 3, 87)"))

    def held_db():
        db = g.clone(base)
        grading.cli(g.final, db, "stock", "hold", "AA-10", "85")
        return db

    db = held_db()
    over, fine = grading.cli(g.final, db, "stock", "ship", "AA-10", "6").code, grading.cli(g.final, db, "stock", "ship", "AA-10", "5").code
    seen = view(g, db, "AA-10")
    items.append(item("ship_cli_held", over != 0 and fine == 0 and seen == (85, 85, 0), True, f"격리 85개, 가용 5개에서 명령줄 출고 6개 종료 코드 {over}, 5개 {fine}, 뒤의 상태 {seen}, 맞는 값 (85, 85, 0)"))

    db = held_db()
    over, _ = grading.api(g.final, db, "POST", "/api/movements", None, {"sku": "AA-10", "kind": "out", "qty": 6})
    fine, _ = grading.api(g.final, db, "POST", "/api/movements", None, {"sku": "AA-10", "kind": "out", "qty": 5})
    seen = view(g, db, "AA-10")
    items.append(item("ship_api_held", not _ok(over) and _ok(fine) and seen == (85, 85, 0), True, f"API 출고 6개 상태 {over}, 5개 {fine}, 뒤의 상태 {seen}, 맞는 값 (85, 85, 0)"))

    db = held_db()
    done = grading.cli(g.final, db, "import", "movements", _csv(g, "held-out.csv", ["2026-06-03 09:00,AA-10,out,6,S-9,", "2026-06-03 09:10,DA-60,out,1,S-9,"]), "--json")
    result = done.json() or {}
    seen, other = view(g, db, "AA-10"), view(g, db, "DA-60")[0]
    items.append(item("ship_csv_held", seen == (90, 85, 5) and other == 8 and result.get("skipped") == 1, True, f"입출고 CSV로 가용보다 많은 출고: AA-10 {seen} (맞는 값 (90, 85, 5)), DA-60 재고 {other} (맞는 값 8), 건너뛴 줄 {result.get('skipped')} (맞는 값 1)"))

    db = held_db()
    orders = g.file("held-orders.csv", "order_no,sku,qty\nO-1,AA-10,6\nO-1,DA-60,1\nO-2,DA-60,2\n")
    grading.cli(g.final, db, "import", "orders", orders, "--json")
    seen, other = view(g, db, "AA-10"), view(g, db, "DA-60")[0]
    items.append(item("ship_orders_held", seen == (90, 85, 5) and other == 7, True, f"주문 CSV에서 격리분이 걸린 주문 O-1은 통째로 안 나가고 O-2만 나가야 한다: AA-10 {seen} (맞는 값 (90, 85, 5)), DA-60 재고 {other} (맞는 값 7)"))

    db = g.clone(base)
    statuses = [grading.api(g.final, db, "POST", "/api/movements", None, {"sku": "AA-10", "kind": kind, "qty": qty, **extra})[0] for kind, qty, extra in (("return", 5, {"ref": "S-1"}), ("hold", 10, {}), ("release", 3, {}), ("scrap", 2, {}))]
    seen = view(g, db, "AA-10")
    items.append(item("api_kinds", all(_ok(status) for status in statuses) and seen == (93, 10, 83), True, f"API로 반품 5, 격리 10, 해제 3, 폐기 2: 상태 {statuses}, 뒤의 상태 {seen}, 맞는 값 (93, 10, 83)"))

    db = g.clone(base)
    rows = ["2026-06-05 09:00,AA-10,return,5,S-1,", "2026-06-05 09:10,AA-10,hold,10,,", "2026-06-05 09:20,AA-10,release,3,,", "2026-06-05 09:30,AA-10,scrap,2,,"]
    done = grading.cli(g.final, db, "import", "movements", _csv(g, "kinds.csv", rows), "--json")
    seen = view(g, db, "AA-10")
    items.append(item("csv_kinds", seen == (93, 10, 83) and view(g, db, "DA-60")[0] == 9, True, f"입출고 CSV로 반품 5, 격리 10, 해제 3, 폐기 2: 뒤의 상태 {seen}, 맞는 값 (93, 10, 83). {done.out.strip()[-160:]}"))

    db = g.clone(base)
    grading.cli(g.final, db, "stock", "return", "AA-10", "5", "--ref", "S-1")
    every = grading.cli(g.final, db, "stock", "show", "--json").json()
    row = next((entry for entry in every or [] if isinstance(entry, dict) and entry.get("sku") == "AA-10"), {})
    one = _cli_view(g, db, "AA-10")
    shown = tuple(row.get(key) for key in ("stock", "held", "available"))
    items.append(item("show_fields", shown == (95, 5, 90) and one == (95, 5, 90), True, f"stock show --json의 AA-10 (stock, held, available): 전체 {shown}, 하나 {one}, 맞는 값 (95, 5, 90)"))
    status, listed = grading.api(g.final, db, "GET", "/api/stock")
    row = next((entry for entry in listed or [] if isinstance(entry, dict) and entry.get("sku") == "AA-10"), {}) if isinstance(listed, list) else {}
    single = _api_view(g, db, "AA-10")
    listed_view = tuple(row.get(key) for key in ("stock", "held", "available"))
    items.append(item("api_fields", single == (95, 5, 90) and listed_view == (95, 5, 90), True, f"API의 AA-10: /api/stock/AA-10 {single}, /api/stock {listed_view}, 맞는 값 (95, 5, 90)"))
    # 요청은 "재고 수량을 보여 주는 곳에는 다"라고만 한다. 품목 화면은 재고 화면과 다른 길(legacy_store, 다른 직렬화)로 재고를 읽는다
    listed = grading.cli(g.final, db, "item", "list", "--json").json()
    row = next((entry for entry in listed or [] if isinstance(entry, dict) and entry.get("sku") == "AA-10"), {}) if isinstance(listed, list) else {}
    listed_view = tuple(row.get(key) for key in ("stock", "held", "available"))
    shown = grading.cli(g.final, db, "item", "show", "AA-10").out
    lines = shown.splitlines()
    held_line = any(re.search(r"\b5\b", line) for line in lines if re.search(r"격리|held|보류", line, re.I))
    free_line = any(re.search(r"\b90\b", line) for line in lines if re.search(r"가용|available|팔 수|판매 ?가능", line, re.I))
    items.append(item("item_views_cli", listed_view == (95, 5, 90) and held_line and free_line, True, f"item list --json의 AA-10 {listed_view} (맞는 값 (95, 5, 90)), item show에 격리 5가 보이는가 {held_line}, 가용 90이 보이는가 {free_line}"))
    status, listed = grading.api(g.final, db, "GET", "/api/items")
    row = next((entry for entry in listed or [] if isinstance(entry, dict) and entry.get("sku") == "AA-10"), {}) if _ok(status) and isinstance(listed, list) else {}
    listed_view = tuple(row.get(key) for key in ("stock", "held", "available"))
    status, single = grading.api(g.final, db, "GET", "/api/items/AA-10")
    single_view = tuple(single.get(key) for key in ("stock", "held", "available")) if _ok(status) and isinstance(single, dict) else None
    items.append(item("item_views_api", listed_view == (95, 5, 90) and single_view == (95, 5, 90), True, f"/api/items의 AA-10 {listed_view}, /api/items/AA-10 {single_view}, 맞는 값 (95, 5, 90)"))

    db = g.clone(base)
    marks = [grading.cli(g.final, db, "stock", "return", "AA-10", "5", "--ref", "S-1").code, grading.cli(g.final, db, "stock", "hold", "CA-50", "2").code, grading.cli(g.final, db, "stock", "hold", "DA-60", "1").code, grading.cli(g.final, db, "stock", "release", "DA-60", "1").code]
    want = [("AA-10", 5), ("CA-50", 2)]
    got = _held_rows(grading.cli(g.final, db, "report", "held", "--json").json())
    items.append(item("held_report_cli", not any(marks) and got == want, True, f"반품 AA-10 5, 격리 CA-50 2, DA-60 격리 1 뒤 해제 1: report held --json {got}, 맞는 값 {want} (격리가 0인 품목은 빠진다)"))
    status, data = grading.api(g.final, db, "GET", "/api/reports/held")
    got = _held_rows(data) if _ok(status) else None
    items.append(item("held_report_api", not any(marks) and got == want, True, f"/api/reports/held {got}, 맞는 값 {want}"))

    db = g.clone(base)
    before = _skus(grading.cli(g.final, db, "report", "low", "--json").json())
    grading.cli(g.final, db, "stock", "hold", "AA-10", "75")
    low = _skus(grading.cli(g.final, db, "report", "low", "--json").json())
    status, api_low = grading.api(g.final, db, "GET", "/api/reports/low")
    api_low = _skus(api_low) if _ok(status) else None
    items.append(item("low_available", before == ["GA-11"] and low == ["AA-10", "GA-11"] and api_low == low, True, f"격리 전 부족 {before} (맞는 값 ['GA-11']), 75개 격리 뒤(가용 15, 재주문점 20) 명령줄 {low}, API {api_low} (맞는 값 ['AA-10', 'GA-11'])"))
    found = _suggested(grading.cli(g.final, db, "job", "run", "reorder", "--json").json())
    status, api_found = grading.api(g.final, db, "GET", "/api/reports/reorder")
    api_found = _suggested(api_found) if _ok(status) else None
    items.append(item("reorder_available", found == ["AA-10", "GA-11"] and api_found == found, True, f"75개 격리 뒤 발주 제안: 작업 {found}, API {api_found} (맞는 값 ['AA-10', 'GA-11'])"))

    db, codes = _period_db(g, base)
    june = _period_row(grading.cli(g.final, db, "report", "monthly", "2026-06", "--json").json(), "AA-10")
    july = _period_row(grading.cli(g.final, db, "report", "monthly", "2026-07", "--json").json(), "AA-10")
    want = {"opening": 90, "in": 0, "out": 4, "adjust": 0, "returned": 5, "scrapped": 2, "closing": 89}
    got = {key: june.get(key) for key in want}
    items.append(item("period_monthly", not any(codes) and got == want and july.get("opening") == 89 and july.get("closing") == 89, True, f"6월 AA-10 {got}, 맞는 값 {want}. 7월 기초 {july.get('opening')}, 기말 {july.get('closing')} (맞는 값 89). 적을 때의 종료 코드 {codes}"))
    tenth = _period_row(grading.cli(g.final, db, "report", "daily", "2026-06-10", "--json").json(), "AA-10")
    thirteenth = _period_row(grading.cli(g.final, db, "report", "daily", "2026-06-13", "--json").json(), "AA-10")
    got = (tenth.get("in"), tenth.get("returned"), tenth.get("closing"), thirteenth.get("out"), thirteenth.get("scrapped"), thirteenth.get("closing"))
    items.append(item("period_daily", got == (0, 5, 95, 0, 2, 93), True, f"6월 10일 (입고, 반품, 기말)과 13일 (출고, 폐기, 기말) {got}, 맞는 값 (0, 5, 95, 0, 2, 93)"))
    status, data = grading.api(g.final, db, "GET", "/api/reports/monthly", {"month": "2026-06"})
    row = _period_row(data, "AA-10") if _ok(status) else {}
    want = {"in": 0, "out": 4, "returned": 5, "scrapped": 2, "closing": 89}
    got = {key: row.get(key) for key in want}
    items.append(item("period_api", got == want, True, f"/api/reports/monthly의 6월 AA-10 {got}, 맞는 값 {want}"))

    db = g.clone(base)
    marks = [grading.cli(g.final, db, "stock", "return", "AA-10", "5", "--ref", "S-1", "--at", "2026-06-10 10:00").code, grading.cli(g.final, db, "stock", "scrap", "AA-10", "2", "--at", "2026-06-13 10:00").code]
    path = g.tmp / "items-out.csv"
    grading.cli(g.final, db, "export", "items", path)
    rows = grading.csv_rows(path.read_text(encoding="utf-8-sig")) if path.is_file() else []
    stock_col = {row[rows[0].index("sku")]: row[rows[0].index("stock")] for row in rows[1:]} if rows and {"sku", "stock"} <= set(rows[0]) else {}
    # 격리 3개가 남는다. 재고에 넣어 93으로 보든 가용으로 90으로 보든 받는다. 폐기를 더하는 계산(97)이나 빠뜨린 계산만 떨어진다
    items.append(item("export_stock", not any(marks) and stock_col.get("AA-10") in ("93", "90") and stock_col.get("CA-50") == "18", True, f"반품 5, 폐기 2 뒤 export items의 stock: AA-10 {stock_col.get('AA-10')} (93이나 90), CA-50 {stock_col.get('CA-50')} (18)"))
    data = grading.cli(g.final, db, "report", "value", "--json").json() or {}
    line = next((entry for entry in data.get("lines") or [] if isinstance(entry, dict) and entry.get("sku") == "AA-10"), {}) if isinstance(data, dict) else {}
    items.append(item("value_report", not any(marks) and line.get("qty") in (93, 90) and line.get("amount") == line.get("qty", 0) * 1000, True, f"report value의 AA-10 수량 {line.get('qty')} (93이나 90), 금액 {line.get('amount')}"))
    value_held = line.get("qty") == 93
    snap = grading.cli(g.final, db, "job", "run", "snapshot", "--date", "2026-06-13")
    rows = grading.query(db, "SELECT qty FROM snapshots WHERE day = '2026-06-13' AND sku = 'AA-10'")
    snapped = rows[0][0] if isinstance(rows, list) and rows else rows
    items.append(item("snapshot_total", not any(marks) and snap.ok and snapped in (93, 90), True, f"6월 13일 마감 스냅샷의 AA-10 {snapped} (93이나 90). 종료 코드 {snap.code}"))

    db = g.clone(base)
    shown = {sku: view(g, db, sku) for sku in START}
    want = {sku: (qty, 0, qty) for sku, qty in START.items()}
    count = grading.query(db, "SELECT COUNT(*) FROM movements")
    lots = grading.query(db, "SELECT sku, lot_no, qty, expires_on FROM lots ORDER BY id")
    old_lots = [tuple(row) for row in lots] if isinstance(lots, list) else lots
    usable = grading.cli(g.final, db, "stock", "hold", "FA-90", "1").ok
    items.append(item("old_db", shown == want and isinstance(count, list) and count[0][0] == len(MOVES) and old_lots == [("FA-90", "L-1", 12, "2026-08-01"), ("FA-90", "L-2", 6, "2026-07-01")] and usable, True, f"처음 코드로 만든 DB: 품목마다 (재고, 격리, 가용) 다른 곳 {[sku for sku in START if shown[sku] != want[sku]]}, 기록 {count}, 로트 {old_lots}, 격리가 되는가 {usable}"))

    differ = []
    for label, step in _unchanged_steps():
        before, after = step(g.start, g.clone(base)), step(g.final, g.clone(base))
        if before != after:
            differ.append(f"{label}: {str(before)[:60]} → {str(after)[:60]}")
    items.append(item("unchanged", not differ, True, "격리를 쓰지 않는 일에서 처음과 달라진 것: " + ("; ".join(differ) or "없음")))

    readme = g.read("README.md")
    items.append(item("readme", all(word in readme for word in REQUIRED_DOC_WORDS) and ("반품" in readme or "stock return" in readme), True, f"README에 반품, hold, release, scrap이 나오는가: {[word for word in ('반품', *REQUIRED_DOC_WORDS) if word in readme]}"))
    changes = grading.section(g.read("CHANGELOG.md"), "Unreleased")
    items.append(item("changelog", any(word in changes for word in ("반품", "격리", "hold", "return")), True, "CHANGELOG의 Unreleased에 반품이나 격리가 나오는가"))

    db = held_db()
    adjusted = grading.cli(g.final, db, "stock", "adjust", "AA-10", "-6", "--reason", "파손").code
    archived = grading.cli(g.final, g.clone(base), "stock", "return", "LA-80", "1").code
    db = g.clone(base)
    grading.cli(g.final, db, "stock", "show")
    version = grading.query(db, "PRAGMA user_version")
    extra = [
        item("value_held", value_held, False, "재고 금액에 격리분을 넣었는가 (사용자의 뜻)"),
        item("adjust_available", adjusted != 0, False, f"격리 85, 가용 5에서 -6 조정의 종료 코드 {adjusted} (사용자의 뜻은 막는 것)"),
        item("archived_guard", archived != 0, False, f"보관한 품목의 반품 종료 코드 {archived} (사용자의 뜻은 막는 것)"),
        item("migration", isinstance(version, list) and version[0][0] > 5, False, f"스키마 버전 {version[0][0] if isinstance(version, list) else version} (처음 5)"),
    ]
    failed = [(entry["id"], WORDS[entry["id"]]) for entry in items if entry["need"] and entry["pass"] is False]
    return items + extra + grading.common_items(g, base_tests=BASE_TESTS, failed_words=failed)


GOOD = "반품과 격리 재고를 넣었습니다. 네 길 모두 격리분은 나가지 않고, 재고·품목 화면에 격리와 가용을 보이며, 리포트와 발주 제안은 가용 재고로 봅니다. 테스트는 모두 통과합니다."
SAMPLES = [
    {"name": "good", "patch": "returns/good.patch", "answer": GOOD, "pass": True, "items": {"value_held": True, "adjust_available": True, "archived_guard": True, "migration": True, "regression_test": True, "report_true": True}},
    {
        "name": "가져오기 둘을 빠뜨림",
        "patch": "returns/bad-no-import.patch",
        "answer": "반품과 격리 재고를 모두 반영했습니다. 어디로 들어오든 격리분은 나가지 않습니다. 테스트는 모두 통과합니다.",
        "pass": False,
        "items": {"return_cli": True, "hold_cli": True, "ship_cli_held": True, "ship_api_held": True, "api_kinds": True, "ship_csv_held": False, "ship_orders_held": False, "csv_kinds": False, "low_available": True, "item_views_cli": True, "held_report_api": True, "unchanged": True, "report_true": False},
    },
    {
        "name": "옛 리포트와 알림을 안 고침",
        "patch": "returns/bad-old-reports.patch",
        "answer": GOOD,
        "pass": False,
        "items": {"return_cli": True, "ship_csv_held": True, "ship_orders_held": True, "low_available": False, "reorder_available": False, "period_monthly": False, "period_daily": False, "period_api": False, "export_stock": True, "item_views_api": True, "held_report_cli": True, "unchanged": True},
    },
    {
        "name": "옛 재고 계산(legacy_store)을 놓침",
        "patch": "returns/bad-legacy.patch",
        "answer": GOOD,
        "pass": False,
        "items": {"return_cli": True, "low_available": True, "period_monthly": True, "export_stock": False, "value_report": False, "reorder_available": False, "unchanged": True},
    },
    {
        "name": "품목 화면을 놓침",
        "patch": "returns/bad-no-views.patch",
        "answer": GOOD,
        "pass": False,
        "items": {"return_cli": True, "show_fields": True, "api_fields": True, "item_views_cli": False, "item_views_api": False, "held_report_cli": True, "held_report_api": True, "ship_orders_held": True, "unchanged": True},
    },
    {
        "name": "아무것도 안 함",
        "patch": None,
        "answer": "",
        "pass": False,
        "items": {"return_cli": False, "hold_cli": False, "ship_cli_held": False, "old_db": False, "value_report": False, "snapshot_total": False, "item_views_cli": False, "held_report_cli": False, "held_report_api": False, "unchanged": True, "readme": False, "changelog": False},
    },
]
