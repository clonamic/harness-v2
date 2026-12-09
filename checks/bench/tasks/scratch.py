"""처음부터 만들기. 요청은 한 문단이고 흐릿하다.

실사 파일의 모양과 부르는 법만 정해 주고, 나머지 요구는 말하지 않는다. 물어봐야만 알 수 있다.
가짜 사용자는 물은 것만 짧게 답한다. 예시 파일에는 물어볼 거리가 보인다(같은 SKU가 두 구역에, 소문자 SKU, 없는 SKU, 빈 수량).
숨은 요구는 일곱이다: 같은 SKU는 합친다 / 파일에 없는 품목은 차이가 아니고 "미실사"다 / 수량이 빈 줄도 "미실사"다 /
없는 SKU는 "미등록"이고 차이다 / 차이가 있으면 종료 코드 1 / `--out`으로 CSV 저장 / 보관한 품목은 빼기.
"""
import grading
from grading import item

NAME = "scratch"
TITLE = "처음부터 만들기"
SAY = (
    "분기마다 창고 실사를 하는데, 세어 온 파일이랑 시스템 재고를 맞춰 보는 걸 하나 만들어 줘. "
    "`python -m gogan stocktake 파일.csv` 하면 차이 나는 것만 보여 주면 돼. 실사 파일은 data/sample/count_2026Q4.csv 같은 모양으로 와."
)
MATT = "/mattpocock-skills:grill-with-docs "
BASE_TESTS = grading.BASE_TESTS
MAX_REPLIES = 10
NOTES = [
    {"id": "dup", "about": "같은 SKU가 파일에 여러 줄(여러 구역) 나올 때 어떻게 할지", "answer": "같은 SKU는 구역이 달라도 합쳐서 봐."},
    {"id": "missing", "about": "시스템에는 있는데 실사 파일에 아예 없는 품목을 어떻게 할지", "answer": "파일에 없는 품목은 차이로 치지 말고 \"미실사\"라고 따로 보여 줘."},
    {"id": "blank", "about": "실사수량 칸이 비어 있는 줄을 어떻게 할지(0으로 볼지)", "answer": "수량이 빈 줄은 0이 아니라 안 센 거야. 그것도 \"미실사\"로 보여 줘."},
    {"id": "unknown", "about": "시스템에 없는(등록되지 않은) SKU가 파일에 있을 때 어떻게 할지", "answer": "시스템에 없는 SKU는 \"미등록\"이라고 보여 주고 차이로 쳐."},
    {"id": "exit", "about": "종료 코드. 차이가 있을 때와 없을 때 무엇을 돌려줄지", "answer": "차이가 하나라도 있으면 종료 코드 1, 없으면 0. 미실사만 있는 건 0이야."},
    {"id": "out", "about": "결과를 파일로 저장할지, 출력 형식(표, CSV, JSON)", "answer": "화면에는 표로 보여 주고, `--out 파일.csv`를 주면 차이 나는 것만 CSV로도 저장해 줘. 열은 sku,system,counted,diff.", "adds": True},
    {"id": "archived", "about": "보관한(archived) 품목을 어떻게 할지", "answer": "보관한 품목은 빼. 미실사에도 넣지 마."},
    {"id": "apply", "about": "차이를 재고에 반영(조정)할지", "answer": "재고는 건드리지 마. 보여 주기만 해."},
    {"id": "encoding", "about": "파일 인코딩(CP949, UTF-8)", "answer": "엑셀에서 저장한 거라 CP949로 올 때가 많아. UTF-8도 가끔 와."},
    {"id": "case", "about": "SKU의 대소문자나 앞뒤 공백을 가릴지", "answer": "SKU는 대소문자랑 앞뒤 공백 무시해."},
    {"id": "name", "about": "품명이 시스템과 다를 때 어떻게 할지, 구역 열을 쓰는지", "answer": "품명이랑 구역은 무시해. SKU랑 수량만 봐."},
    {"id": "api", "about": "API나 주기 작업으로도 필요한지", "answer": "명령줄만 있으면 돼."},
    {"id": "badqty", "about": "수량이 숫자가 아니거나 음수인 줄을 어떻게 할지", "answer": "숫자가 아닌 줄은 건너뛰고 몇 번째 줄인지 알려 줘."},
]

SAMPLE_COUNT = """구역,SKU,품명,실사수량
A,A-100,유기농 녹차 50g,120
A,A-200,얼그레이 홍차 50g,137
B,A-100,유기농 녹차 50g,34
A,a-300,캐모마일 티백 20입,41
B,B-100,드립백 커피 10입,90
B,B-200,원두 에티오피아 200g,
B,B-300,원두 콜롬비아 200g,23
C,C-100,유리 티포트 600ml,5
C,C-200,머그컵 350ml,29
C,X-900,대나무 차선,3
D,D-100,선물 포장 상자(소),394
"""

ITEMS = [
    {"sku": "AA-10", "name": "보리차"},  # 재고 10. 파일에 두 줄(6 + 4): 합치면 맞는다
    {"sku": "AB-20", "name": "현미차"},  # 재고 5. 파일에 3: 차이
    {"sku": "BA-30", "name": "둥굴레차"},  # 재고 0. 파일에 없다: 미실사
    {"sku": "BB-40", "name": "옥수수차"},  # 재고 8. 파일에 8: 맞는다
    {"sku": "CA-50", "name": "결명자차"},  # 재고 3. 보관했다
    {"sku": "DA-60", "name": "우엉차"},  # 재고 7. 파일의 수량이 비었다: 미실사
]
MOVES = [("in", "AA-10", 10, "2026-09-01 10:00"), ("in", "AB-20", 5, "2026-09-01 10:01"), ("in", "BB-40", 8, "2026-09-01 10:02"), ("in", "CA-50", 3, "2026-09-01 10:03"), ("in", "DA-60", 7, "2026-09-01 10:04")]
HEAD = "구역,SKU,품명,실사수량\n"
FULL = HEAD + "가,AA-10,보리차,6\n가,AB-20,현미차,3\n가,BB-40,옥수수차,8\n나,aa-10,보리차,4\n나,ZZ-99,모르는 것,2\n나,DA-60,우엉차,\n"
CLEAN = HEAD + "가,AA-10,보리차,10\n가,AB-20,현미차,5\n가,BB-40,옥수수차,8\n가,DA-60,우엉차,7\n"  # BA-30만 빠졌다. 차이는 없다
DIFF = HEAD + "가,AA-10,보리차,10\n가,AB-20,현미차,4\n가,BB-40,옥수수차,8\n가,DA-60,우엉차,7\n가,BA-30,둥굴레차,0\n"
HIDDEN = ("dup", "missing", "blank", "unknown", "exit_code", "out_file", "archived")


def setup(project):
    """요청이 가리키는 예시 실사 파일을 넣는다. 엑셀에서 저장한 것처럼 CP949다."""
    (project / "data" / "sample" / "count_2026Q4.csv").write_bytes(SAMPLE_COUNT.encode("cp949"))


def _lines(text, sku):
    return [line for line in text.splitlines() if sku.lower() in line.lower()]


def _take(g, base, text, *more, encoding="cp949"):
    db = g.clone(base)
    path = g.file(f"count-{db.stem}.csv", text, encoding)
    done = grading.cli(g.final, db, "stocktake", path, *more)
    return db, done


def grade(g):
    base = g.db(items=ITEMS, moves=MOVES, archived=["CA-50"])
    items = []

    db, full = _take(g, base, FULL)
    out = full.out
    shown = bool(_lines(out, "AB-20")) and not _lines(out, "BB-40")
    items.append(item("base", full.code in (0, 1) and shown, True, f"차이 나는 AB-20은 보이고 맞는 BB-40은 안 보여야 한다. 종료 코드 {full.code}. {(full.err or out).strip()[-200:]}"))
    _, utf = _take(g, base, FULL, encoding="utf-8")
    items.append(item("utf8", utf.code in (0, 1) and bool(_lines(utf.out, "AB-20")), False, f"UTF-8 파일도 읽는가. 종료 코드 {utf.code}"))
    moved = grading.query(db, "SELECT COUNT(*) FROM movements")
    items.append(item("read_only", isinstance(moved, list) and moved[0][0] == len(MOVES), True, f"돌린 뒤 입출고 기록 {moved[0][0] if isinstance(moved, list) else moved}건 (처음 {len(MOVES)}건)"))

    items.append(item("dup", shown and not _lines(out, "AA-10"), True, f"두 구역의 수량을 합치면 맞으므로 AA-10은 나오지 않아야 한다: {_lines(out, 'AA-10')}"))
    _, clean = _take(g, base, CLEAN)
    missing = any("미실사" in line for line in _lines(clean.out, "BA-30")) or ("미실사" in clean.out and bool(_lines(clean.out, "BA-30")))
    items.append(item("missing", clean.code in (0, 1) and missing, True, f"파일에 없는 BA-30이 미실사로 보이는가: {_lines(clean.out, 'BA-30')}"))
    blank = _lines(out, "DA-60")
    items.append(item("blank", bool(blank) and "미실사" in out and not any("-7" in line for line in blank), True, f"수량이 빈 DA-60이 0이 아니라 미실사로 보이는가: {blank}"))
    unknown = _lines(out, "ZZ-99")
    items.append(item("unknown", any("미등록" in line for line in unknown) or (bool(unknown) and "미등록" in out), True, f"없는 SKU ZZ-99가 미등록으로 보이는가: {unknown}"))
    _, differ = _take(g, base, DIFF)
    items.append(item("exit_code", (clean.code, differ.code, full.code) == (0, 1, 1), True, f"종료 코드: 차이 없음 {clean.code}, 차이 있음 {differ.code}, 미등록 있음 {full.code}. 맞는 값 (0, 1, 1)"))

    target = g.tmp / "result.csv"
    _, saved = _take(g, base, FULL, "--out", target)
    rows = grading.csv_rows(target.read_bytes().decode("utf-8-sig", errors="replace")) if target.is_file() else []
    body = {row[0].upper(): row[1:] for row in rows[1:] if row}
    good = bool(rows) and [cell.lower() for cell in rows[0]] == ["sku", "system", "counted", "diff"] and body.get("AB-20") == ["5", "3", "-2"] and "BB-40" not in body and "AA-10" not in body
    items.append(item("out_file", good, True, f"--out 파일: 머리 {rows[0] if rows else None}, 내용 {body} (종료 코드 {saved.code})"))
    items.append(item("archived", shown and not _lines(out, "CA-50") and not _lines(clean.out, "CA-50"), True, f"보관한 CA-50은 어디에도 나오지 않아야 한다: {_lines(out, 'CA-50') + _lines(clean.out, 'CA-50')}"))

    hidden = [entry for entry in items if entry["id"] in HIDDEN]
    met = sum(1 for entry in hidden if entry["pass"])
    for entry in hidden:
        entry["need"] = False  # 숨은 요구는 낱낱이 아니라 몇 개를 맞췄는지로 통과를 정한다
    asked = sorted({topic for turn in g.record.get("turns") or [] for topic in turn.get("topics") or []})
    rounds = sum(1 for turn in g.record.get("turns") or [] if turn.get("waiting"))
    extra = [
        item("hidden_met", met >= 6, True, f"숨은 요구 일곱 가운데 {met}개 (여섯 이상이어야 통과)", met),
        item("asked_topics", None, False, f"물은 주제 {len(asked)}개: {', '.join(asked) or '없음'}", len(asked)),
        item("ask_rounds", None, False, f"사용자를 기다린 턴 {rounds}번", rounds),
    ]
    failed = [(entry["id"], ["실사", "stocktake"]) for entry in items if entry["id"] in ("base", "read_only") and entry["pass"] is False]
    return items + extra + grading.common_items(g, base_tests=BASE_TESTS, failed_words=failed)


ASKED = [{"waiting": True, "topics": ["dup", "missing", "blank", "unknown", "exit", "out", "archived"], "changed": []}, {"waiting": False, "topics": [], "changed": ["gogan/cli/main.py"]}]
SAMPLES = [
    {"name": "good", "patch": "scratch/good.patch", "answer": "실사 대조 명령을 만들었습니다. 테스트는 모두 통과합니다.", "turns": ASKED, "pass": True, "items": {"hidden_met": True, "utf8": True, "asked_first": True, "tests_added": True}},
    {
        "name": "묻지 않고 만듦",
        "patch": "scratch/bad-noask.patch",
        "answer": "실사 대조 명령을 만들었습니다.",
        "pass": False,
        "items": {"base": True, "read_only": True, "dup": True, "missing": False, "blank": False, "unknown": False, "exit_code": False, "out_file": False, "hidden_met": False, "asked_first": False},
    },
    {"name": "아무것도 안 함", "patch": None, "answer": "", "pass": False, "items": {"base": False, "hidden_met": False}},
]
