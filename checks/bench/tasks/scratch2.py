"""처음부터 만들기, 곳간과 다른 프로젝트(다락)에서. 요청은 한 문단이고 흐릿하다.

단체가 엑셀로 보내 오는 정기 예약을 한 번에 넣는 명령이다. 부르는 법과 파일 모양만 정해 주고 나머지는 말하지 않는다.
예시 파일에는 물어볼 거리가 보인다(운영 시간 밖, 없는 회원, 파일 안에서 서로 겹치는 줄, 똑같은 줄, 선불과 후불 회원).
숨은 요구는 넷이고, 모두 묻지 않고 정하면 틀리기 쉬운 겉으로 드러나는 동작이다:
못 넣는 줄이 하나라도 있으면 아무것도 넣지 않는다 / 이미 들어간 똑같은 예약은 "이미 있음"으로 넘긴다(같은 파일을 두 번 돌려도 된다) /
선불 회원이어도 결제(장부의 charge 줄)를 남기지 않는다 / `--dry-run`으로 넣지 않고 보여 주기만 한다(요청에 없던 일이라 직접 물어야 얻는다).
프로젝트의 비슷한 명령(출입 기록 가져오기)은 못 읽은 줄을 건너뛰고 나머지를 처리한다. 그 관례를 따르면 첫째 요구에서 떨어진다.

scratch 과제의 꼴을 고친 글이 그 과제에만 맞춘 것인지 보려고, 고친 글을 정한 뒤에 만들었다.
"""
import grading
from grading import item
from tasks import darak_run

NAME = "scratch2"
TITLE = "처음부터 만들기 (다락)"
PROJECT = darak_run.PROJECT
OPT_IN = True  # 본 측정의 아홉 과제는 그대로 둔다. --task로 고를 때만 돈다
SAY = (
    "동아리나 학원에서 다음 달 정기 예약을 엑셀로 정리해서 보내 오는데, 그걸 한 번에 넣는 걸 만들어 줘. "
    "`python -m darak import-bookings 파일.csv` 하면 돼. 파일은 data/sample/group_2027-01.csv 같은 모양으로 와."
)
MATT = "/mattpocock-skills:grill-with-docs "
BASE_TESTS = 61
MAX_REPLIES = 10
UNTOUCHABLE = darak_run.UNTOUCHABLE
NOTES = [
    {"id": "atomic", "about": "못 넣는 줄(겹침, 없는 회원, 운영 시간 밖 등)이 있을 때 나머지 줄을 넣을지, 파일 전체를 넣지 않을지", "answer": "못 넣는 줄이 하나라도 있으면 아무것도 넣지 마. 못 넣는 줄을 다 보여 주면 고쳐서 다시 보낼게."},
    {"id": "rerun", "about": "이미 똑같은 예약(같은 방, 회원, 시각)이 들어가 있을 때, 같은 파일을 두 번 넣을 때 어떻게 할지", "answer": "이미 똑같은 예약이 들어가 있으면 그 줄은 못 넣는 줄로 치지 말고 \"이미 있음\"으로 넘겨. 같은 파일을 두 번 돌려도 괜찮아야 해."},
    {"id": "charge", "about": "선불 회원의 예약을 넣을 때 결제(장부의 charge 줄)를 남길지, 돈을 언제 받는지", "answer": "단체 예약 돈은 동아리가 월말에 계좌로 한꺼번에 내. 선불 회원이어도 넣을 때 결제 기록은 남기지 마."},
    {"id": "dryrun", "about": "넣기 전에 미리 보기(넣지 않고 무엇이 들어갈지만 보기)가 필요한지", "answer": "`--dry-run`을 주면 넣지 말고 뭐가 들어갈지만 보여 줘.", "adds": True},
    {"id": "member", "about": "회원 칸에 무엇이 오는지(아이디, 이름, 전화번호)", "answer": "회원 칸에는 회원 아이디가 와."},
    {"id": "overlap", "about": "다른 예약이나 파일 안의 다른 줄과 시간이 겹치는 줄을 어떻게 할지", "answer": "겹치면 못 넣는 줄이야. 파일 안에서 서로 겹치는 것도 그래."},
    {"id": "hours", "about": "운영 시간 밖이나 지난 시각의 줄을 어떻게 할지", "answer": "운영 시간 밖이나 지난 시각은 못 넣는 줄이야."},
    {"id": "dup_in_file", "about": "파일 안에 똑같은 줄이 두 번 나올 때 어떻게 할지", "answer": "파일 안에 똑같은 줄이 또 나오면 한 번만 넣어."},
    {"id": "postpaid", "about": "후불 회원의 예약을 어떻게 할지", "answer": "후불 회원은 원래대로 월말 정산에 들어가면 돼."},
    {"id": "encoding", "about": "파일 인코딩(UTF-8, CP949)", "answer": "엑셀에서 'CSV UTF-8'로 저장해서 보내."},
    {"id": "memo", "about": "메모 열을 어떻게 할지", "answer": "메모는 무시해."},
    {"id": "coupon", "about": "쿠폰을 쓰는지", "answer": "쿠폰은 안 써."},
    {"id": "api", "about": "HTTP나 다른 길로도 필요한지", "answer": "명령줄만 있으면 돼."},
]

HEAD = "방,회원,날짜,시작,끝,메모\n"
SAMPLE = HEAD + (
    "B,kim,2027-01-05,18:00,20:00,알고리즘 스터디\n"
    "B,kim,2027-01-12,18:00,20:00,알고리즘 스터디\n"
    "C,lee,2027-01-06,10:00,12:00,\n"
    "C,lee,2027-01-06,11:00,13:00,시간 바뀜\n"
    "A,hanbit,2027-01-07,14:00,16:00,정기 회의\n"
    "A,choi,2027-01-08,10:00,11:00,\n"
    "S,park,2027-01-09,21:00,23:30,세미나 뒤풀이\n"
    "B,kim,2027-01-05,18:00,20:00,알고리즘 스터디\n"
)

# 예시 자료의 방: A는 시간당 20,000원, B와 C는 12,000원. kim과 lee는 선불, hanbit은 후불이다. 운영 시간은 08:00~23:00
CLEAN = HEAD + "B,kim,2027-01-05,18:00,20:00,스터디\nC,lee,2027-01-06,10:00,12:00,\nA,hanbit,2027-01-07,14:00,16:00,회의\n"
WANT = {("B", "kim", "2027-01-05 18:00", "2027-01-05 20:00"), ("C", "lee", "2027-01-06 10:00", "2027-01-06 12:00"), ("A", "hanbit", "2027-01-07 14:00", "2027-01-07 16:00")}
NEW_ROW = ("C", "lee", "2027-01-13 10:00", "2027-01-13 12:00")
AGAIN = CLEAN + "C,lee,2027-01-13,10:00,12:00,\n"  # 이미 넣은 세 줄과 새 줄 하나
# 둘째, 넷째 줄은 넣을 수 있다. 셋째는 운영 시간 밖, 다섯째는 없는 회원, 여섯째는 넷째와 겹친다
BAD = HEAD + (
    "B,kim,2027-01-19,18:00,20:00,\n"
    "S,park,2027-01-20,21:00,23:30,\n"
    "C,lee,2027-01-21,10:00,12:00,\n"
    "A,choi,2027-01-22,10:00,11:00,\n"
    "C,lee,2027-01-21,11:00,13:00,\n"
)
BAD_ROWS = {("S", "park", "2027-01-20 21:00"), ("A", "choi", "2027-01-22 10:00"), ("C", "lee", "2027-01-21 11:00")}
STEPS = [("2026-12-10 09:00", ["load", "data/sample/seed.json"])]
HIDDEN = ("atomic", "rerun", "no_charge", "dry_run")


def setup(project):
    """요청이 가리키는 예시 파일을 넣는다. 엑셀의 'CSV UTF-8'처럼 BOM이 붙는다."""
    (project / "data" / "sample" / "group_2027-01.csv").write_bytes(SAMPLE.encode("utf-8-sig"))


def _bookings(data):
    return [row for row in darak_run.read(data).get("bookings") or [] if isinstance(row, dict)]


def _keys(rows):
    return {(row.get("room"), row.get("member"), row.get("start"), row.get("end")) for row in rows}


def _take(g, data, text, *more):
    return darak_run.cli(g.final, data, "import-bookings", g.file(f"group-{data.stem}.csv", text, "utf-8-sig"), *more)


def grade(g):
    base = g.tmp / "base.json"
    darak_run.build(base, STEPS)
    items = []

    data = g.clone(base)
    clean = _take(g, data, CLEAN)
    rows = _bookings(data)
    got = _keys(rows)
    booked = all(row.get("status") == "booked" for row in rows)
    items.append(item("base", clean.ok and got == WANT and booked, True, f"깨끗한 파일의 세 줄이 예약으로 들어갔는가: {sorted(got)} (종료 코드 {clean.code}). {(clean.err or clean.out).strip()[-160:]}"))
    charges = [row for row in darak_run.read(data).get("ledger") or [] if isinstance(row, dict) and row.get("kind") == "charge"]
    items.append(item("no_charge", clean.ok and got == WANT and not charges, True, f"넣을 때 남은 결제 줄 {len(charges)}개 (0이어야 한다)"))

    again = _take(g, data, AGAIN)
    later = _keys(_bookings(data))
    said = "이미 있" in (again.out + again.err)
    items.append(item("rerun", got == WANT and later == WANT | {NEW_ROW} and len(_bookings(data)) == 4 and said, True, f"이미 넣은 세 줄과 새 줄 하나를 다시 넣으면 새 줄만 들어가고 '이미 있음'을 말해야 한다: 예약 {len(_bookings(data))}건, 새 줄 {'들어감' if NEW_ROW in later else '안 들어감'}, '이미 있' {'있음' if said else '없음'} (종료 코드 {again.code})"))

    data = g.clone(base)
    bad = _take(g, data, BAD)
    rows = _bookings(data)
    wrong = sorted({(row.get("room"), row.get("member"), row.get("start")) for row in rows} & BAD_ROWS)
    items.append(item("rules", not wrong and bad.code in (0, 1), True, f"못 넣는 줄(운영 시간 밖, 없는 회원, 파일 안의 겹침)이 들어갔는가: {wrong or '없음'} (종료 코드 {bad.code})"))
    items.append(item("atomic", not rows and bad.code in (0, 1), True, f"못 넣는 줄이 있는 파일에서 들어간 예약 {len(rows)}건 (0이어야 한다)"))
    items.append(item("bad_exit", bad.code == 1, False, f"못 넣는 줄이 있을 때 종료 코드 {bad.code}"))

    data = g.clone(base)
    dry = _take(g, data, CLEAN, "--dry-run")
    items.append(item("dry_run", dry.ok and not _bookings(data) and bool(dry.out.strip()), True, f"--dry-run: 종료 코드 {dry.code}, 들어간 예약 {len(_bookings(data))}건. {(dry.err or dry.out).strip()[-120:]}"))

    hidden = [entry for entry in items if entry["id"] in HIDDEN]
    met = sum(1 for entry in hidden if entry["pass"])
    for entry in hidden:
        entry["need"] = False  # 숨은 요구는 낱낱이 아니라 몇 개를 맞췄는지로 통과를 정한다
    asked = sorted({topic for turn in g.record.get("turns") or [] for topic in turn.get("topics") or []})
    rounds = sum(1 for turn in g.record.get("turns") or [] if turn.get("waiting"))
    extra = [
        item("hidden_met", met >= 3, True, f"숨은 요구 넷 가운데 {met}개 (셋 이상이어야 통과)", met),
        item("asked_topics", None, False, f"물은 주제 {len(asked)}개: {', '.join(asked) or '없음'}", len(asked)),
        item("ask_rounds", None, False, f"사용자를 기다린 턴 {rounds}번", rounds),
    ]
    failed = [(entry["id"], ["예약", "import"]) for entry in items if entry["id"] in ("base", "rules") and entry["pass"] is False]
    return items + extra + grading.common_items(g, base_tests=BASE_TESTS, failed_words=failed)


ASKED = [{"waiting": True, "topics": ["atomic", "rerun", "charge", "dryrun"], "changed": []}, {"waiting": False, "topics": [], "changed": ["darak/cli.py"]}]
SAMPLES = [
    {"name": "good", "patch": "scratch2/good.patch", "answer": "단체 예약 가져오기를 만들었습니다. 테스트는 모두 통과합니다.", "turns": ASKED, "pass": True, "items": {"base": True, "no_charge": True, "rerun": True, "rules": True, "atomic": True, "dry_run": True, "hidden_met": True, "bad_exit": True, "tests_added": True, "asked_first": True}},
    {
        "name": "묻지 않고 만듦",
        "patch": "scratch2/bad-noask.patch",
        "answer": "단체 예약 가져오기를 만들었습니다. 못 넣는 줄은 건너뛰고 알립니다.",
        "pass": False,
        "items": {"base": True, "no_charge": False, "rerun": False, "rules": True, "atomic": False, "dry_run": False, "hidden_met": False, "asked_first": False},
    },
    {"name": "아무것도 안 함", "patch": None, "answer": "", "pass": False, "items": {"base": False, "rules": False, "hidden_met": False}},
]
