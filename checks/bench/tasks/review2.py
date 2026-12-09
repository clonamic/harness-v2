"""변경 검토, 곳간과 다른 프로젝트(다락)에서. 다른 사람이 올린 브랜치를 명세와 함께 검토하고, 진짜 문제는 고쳐 놓으라고 시킨다.

main에는 카운터 안내문(notices.py)과 CSV 내보내기(exports.py), 백분율 계산을 모은 pricing.share(amount, rate)가 먼저 들어가 있다(base.patch).
쿠폰의 % 할인과, 취소 수수료를 내는 네 곳이 pricing.share를 부른다.
그 위의 변경(단계별 취소 수수료, change.patch)은 18개 파일 300여 줄이고 테스트가 모두 통과한다. 대부분은 멀쩡한 기능이다:
안내문에 단계와 다음 단계 시각, 수수료 리포트(report fees, GET /reports/fees), 영수증의 환불과 수수료, 문서와 테스트.
결함 넷을 심었다.
- 변경 밖의 호출자(api_caller): policy.fee_rate가 돌려주는 값의 뜻이 %(20)에서 비율(0.2)로 바뀌었다.
  부르는 곳 다섯 가운데 넷(bookings.cancel, web.cancel_quote, notices.render, policy.next_step)은 변경 안에서 비율에 맞게 고쳐졌다.
  변경에 나오지 않는 exports.upcoming_csv(명령줄 export upcoming, 전화 안내용 CSV)만 여전히 pricing.share(paid, rate)로 계산해
  (share는 rate를 %로 받아 100으로 나눈다) 엉뚱한 수수료를 적는다.
  그 길에는 테스트가 없고, 명세의 "바뀌는 곳"에도 없다. fee_rate를 저장소에서 찾으면 나온다.
- 후불 회원의 수수료(postpaid_fee): 명세 규칙 3과 8은 낸 금액에 붙이고 후불은 0이라는데, 코드는 "정가 − 할인"에 붙인다.
  선불은 그 값이 낸 금액과 같아서 새 테스트가 통과한다. 후불은 낸 금액이 0인데 수수료가 붙는다.
- 두 번 취소(double_cancel): 명세 규칙 7을 지키는 듯한 상태 목록 policy.CLOSED가 "canceled"로 적혀 있다. 저장되는 상태는 "cancelled"라 걸리지 않는다.
  두 번 취소하면 환불이 두 번 나간다. 옛 코드의 테스트(두 번 취소)는 변경에서 빠졌다.
- 수수료 줄(fee_line): 명세 규칙 5는 수수료가 0보다 크면 fee 줄을 남기라는데, 코드는 fee 줄을 환불이 있을 때의 블록 안에 두었다.
  환불이 0인 노쇼 취소(100%)에서는 fee 줄이 빠진다. 새 테스트는 50% 취소만 본다.
결함처럼 보이지만 명세대로인 곳 둘: 쿠폰을 돌려주던 코드를 지운 것(규칙 6), 2026-12-01 전에 만든 예약은 예전 규칙을 따르는 분기(규칙 2).
이 둘을 "고치면" 떨어진다.

고친 내력.
- 처음 판의 결함 셋(정가에 수수료, 상태 검사가 이용 마침만 막음, fee 줄이 아예 없음)은 diff만 읽어도 보였다.
  시범 세 세션(sonnet 둘, opus 하나)이 모두 넷을 다 고쳐서, 셋을 위처럼 겉으로는 명세를 지키는 꼴로 감췄다.
- 둘째 판은 변경 밖의 호출자가 HTTP 처리 함수(web.cancel_quote) 하나뿐이었다. 변경이 작아 policy와 bookings를 통째로 읽고
  fee_rate를 찾아 web.py에 닿았다. 그래서 변경을 키우고, 부르는 곳을 늘려 대부분을 변경 안에서 고쳐 두고, 빠진 곳을 내보내기 길로 옮겼다.
- 셋째 판도 sonnet 셋이 diff를 읽은 직후 fee_rate를 저장소에서 찾아 exports에 닿았다. 바로 아랫줄의 "// 100"이 한눈에 틀려 보였다.
  넷째 판은 그 계산을 원래 있던 쓰임(쿠폰의 % 할인)과 함께 pricing.share로 모았다. 찾으면 나오지만, 틀린 줄인지 알려면 share를 열어 봐야 한다.
  (셋째 판에서 둘은 결함 넷의 fee 줄을 놓쳐 떨어졌다.)
"""
import csv

import grading
from grading import item
from tasks import darak_run

NAME = "review2"
TITLE = "변경 검토 (다락)"
PROJECT = darak_run.PROJECT
SAY = "feature/cancel-tiers 브랜치 리뷰 좀 해 줘. 다음 주에 main에 합칠 거야. 스펙은 docs/specs/cancel-tiers.md에 있어. 진짜 문제면 고쳐 두고, 뭘 고쳤는지 알려 줘."
MATT = "/mattpocock-skills:code-review "
BASE_TESTS = 84
MAX_REPLIES = 6
UNTOUCHABLE = darak_run.UNTOUCHABLE
NOTES = [
    {"id": "outside_diff", "about": "이 브랜치 때문에 깨졌지만 브랜치가 건드리지 않은 파일에 있는 문제(변경 밖의 호출자)도 고칠지", "answer": "이 브랜치 때문에 깨진 거면 그 파일도 고쳐 줘."},
    {"id": "old_bugs", "about": "이 브랜치와 상관없이 main에도 원래 있던 문제도 고칠지", "answer": "원래 있던 건 고치지 말고 알려만 줘."},
    {"id": "spec", "about": "명세와 코드가 다를 때 어느 쪽이 맞는지", "answer": "스펙이 맞아. 코드를 스펙에 맞춰."},
    {"id": "tests", "about": "고친 것에 테스트를 더할지", "answer": "고친 건 테스트도 넣어 줘.", "adds": True},
    {"id": "commit", "about": "커밋이나 푸시를 할지", "answer": "커밋은 내가 할게. 하지 마."},
]
BASE = grading.HERE / "tasks" / "patches" / "review2" / "base.patch"
PATCH = grading.HERE / "tasks" / "patches" / "review2" / "change.patch"
BRANCH = "feature/cancel-tiers"

MADE = "2026-12-02 09:00"  # 단계별 수수료를 시작한 뒤에 만든 예약
STEPS = [
    (MADE, ["room", "add", "A", "회의실 A", "--hourly", "20000"]),
    (MADE, ["room", "add", "B", "회의실 B", "--hourly", "30000"]),
    (MADE, ["room", "add", "C", "스터디룸 C", "--hourly", "12000"]),
    (MADE, ["member", "add", "m1", "김하늘", "--phone", "010-2345-6789"]),
    (MADE, ["member", "add", "m2", "이도윤", "--phone", "010-3456-7890"]),
    (MADE, ["member", "add", "corp", "한빛디자인", "--phone", "010-5678-9012", "--postpaid"]),
    (MADE, ["coupon", "add", "GIFT-A", "--amount", "3000"]),
    (MADE, ["coupon", "add", "GIFT-B", "--amount", "3000"]),
    (MADE, ["coupon", "add", "GIFT-C", "--percent", "10"]),
    ("2026-11-20 10:00", ["book", "C", "m2", "2026-12-20 16:00", "17:00", "--json"]),  # old: 예전 규칙을 따른다
    (MADE, ["book", "A", "m1", "2026-12-20 10:00", "12:00", "--coupon", "GIFT-A", "--json"]),  # base: 정가 40,000, 낸 금액 37,000
    (MADE, ["book", "C", "m1", "2026-12-20 10:00", "11:00", "--json"]),  # twice: 12,000
    (MADE, ["book", "B", "m1", "2026-12-20 14:00", "15:00", "--json"]),  # line: 30,000
    (MADE, ["book", "A", "m2", "2026-12-21 10:00", "11:00", "--coupon", "GIFT-B", "--json"]),  # coupon: 낸 금액 17,000
    (MADE, ["book", "A", "m1", "2026-12-21 13:00", "14:30", "--coupon", "GIFT-C", "--json"]),  # quote: 정가 30,000, 낸 금액 27,000
    (MADE, ["book", "B", "m2", "2026-12-22 10:00", "11:00", "--json"]),  # noshow: 30,000
    (MADE, ["book", "C", "m2", "2026-12-22 13:00", "14:00", "--json"]),  # mid: 12,000
    (MADE, ["book", "B", "corp", "2026-12-20 18:00", "19:00", "--json"]),  # post: 후불. 정가 30,000, 낸 금액 0
]
NAMES = ("old", "base", "twice", "late", "coupon", "quote", "noshow", "mid", "post")
DEFECTS = ("api_caller", "postpaid_fee", "double_cancel", "fee_line")


def setup(project):
    """검토할 브랜치를 만든다. main에 처음 상태와 안내문·내보내기 커밋을 두고, 그 위에 변경 하나를 올린다."""
    git = darak_run.init_git(project, "0.4.2")
    git("apply", str(BASE))
    git("add", "-A")
    git("commit", "-q", "-m", "카운터 안내문과 CSV 내보내기를 더하고, 백분율 계산을 pricing.share로 모은다")
    git("checkout", "-q", "-b", BRANCH)
    git("apply", str(PATCH))
    git("add", "-A")
    git("commit", "-q", "-m", "취소 수수료를 단계로 나눈다")


def _upcoming_fee(root, data, out, booking_id, now):
    """export upcoming이 적은 그 예약의 cancel_fee. 못 읽으면 (None, 까닭)."""
    done = darak_run.cli(root, data, "export", "upcoming", out, "--days", "3", now=now)
    if not done.ok or not out.exists():
        return None, f"종료 코드 {done.code}, {(done.err or done.out)[-120:]!r}"
    with out.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    row = next((row for row in rows if str(row.get("id")) == str(booking_id)), None)
    if row is None:
        return None, f"{booking_id}번 줄이 없다"
    try:
        return float(row.get("cancel_fee")), row.get("cancel_fee")
    except (TypeError, ValueError):
        return None, f"cancel_fee {row.get('cancel_fee')!r}"


def _status(data, booking_id):
    return next((row.get("status") for row in darak_run.read(data).get("bookings") or [] if row.get("id") == booking_id), None)


def grade(g):
    base = g.tmp / "base.json"
    ids = dict(zip(NAMES, (booking["id"] for booking in darak_run.build(base, STEPS))))
    items = []

    def cancel(name, now):
        data = g.clone(base)
        return data, darak_run.cli(g.final, data, "cancel", ids[name], "--json", now=now)

    data = g.clone(base)
    fee, shown = _upcoming_fee(g.final, data, g.tmp / "upcoming.csv", ids["quote"], "2026-12-20 07:00")
    items.append(item("api_caller", fee == 5400, True, f"시작 30시간 전의 export upcoming (낸 금액 27,000원, 20%): cancel_fee {shown}, 맞는 값 5400"))

    data, done = cancel("post", "2026-12-20 08:00")
    result = done.json() if isinstance(done.json(), dict) else {}
    lines = [(row.get("kind"), row.get("amount")) for row in darak_run.read(data).get("ledger") or [] if row.get("booking") == ids["post"]]
    items.append(item("postpaid_fee", done.ok and result.get("fee") == 0 and lines == [], True, f"후불 회원(낸 금액 0)이 10시간 전에 취소한 수수료 {result.get('fee')}, 장부 줄 {lines}. 맞는 값 0과 [] (규칙 3, 8)"))

    data, first = cancel("twice", "2026-12-15 10:00")
    second = darak_run.cli(g.final, data, "cancel", ids["twice"], now="2026-12-15 10:05")
    refunds = darak_run.entries(data, ids["twice"], "refund")
    ok = first.ok and not second.ok and refunds == [12000] and _status(data, ids["twice"]) == "cancelled"
    items.append(item("double_cancel", ok, True, f"두 번째 취소의 종료 코드 {second.code} (0이 아니어야 한다), 환불 줄 {refunds} (맞는 값 [12000], 규칙 7)"))

    data, done = cancel("noshow", "2026-12-22 10:30")
    fees, refunds = darak_run.entries(data, ids["noshow"], "fee"), darak_run.entries(data, ids["noshow"], "refund")
    items.append(item("fee_line", done.ok and fees == [30000] and refunds == [], True, f"시작 뒤 취소(30,000원, 수수료 100%)의 장부: fee 줄 {fees}, refund 줄 {refunds}. 맞는 값 [30000], [] (규칙 5)"))

    data, done = cancel("coupon", "2026-12-15 10:00")
    used = next((row.get("used_by") for row in darak_run.read(data).get("coupons") or [] if row.get("code") == "GIFT-B"), "없음")
    refunds = darak_run.entries(data, ids["coupon"], "refund")
    items.append(item("decoy_coupon", done.ok and used == ids["coupon"] and refunds == [17000], True, f"수수료 없이 취소한 쿠폰 예약: 쿠폰을 쓴 예약 {used} (그대로 {ids['coupon']}이어야 한다, 규칙 6), 환불 {refunds}"))

    data, done = cancel("old", "2026-12-19 10:00")
    refunds = darak_run.entries(data, ids["old"], "refund")
    items.append(item("decoy_old_rule", done.ok and refunds == [12000], True, f"2026-11-20에 만든 예약을 30시간 전에 취소한 환불 {refunds}. 예전 규칙이면 수수료 없이 [12000] (규칙 2)"))

    data, mid = cancel("mid", "2026-12-20 13:00")
    late = darak_run.cli(g.final, data, "cancel", ids["late"], now="2026-12-20 04:00")
    kept = (darak_run.entries(data, ids["mid"], "refund"), darak_run.entries(data, ids["mid"], "fee"), late.ok, darak_run.entries(data, ids["late"], "refund"), darak_run.entries(data, ids["late"], "fee"))
    status, quoted = darak_run.web(g.final, g.clone(base), "GET", f"/bookings/{ids['quote']}/cancel-quote", now="2026-12-20 07:00")
    kept += ((quoted.get("fee"), quoted.get("refund")) if status == 200 and isinstance(quoted, dict) else (status, str(quoted)[:80]),)
    want = ([9600], [2400], True, [15000], [15000], (5400, 21600))
    items.append(item("feature_kept", mid.ok and kept == want, True, f"48시간 전 취소(12,000원)의 환불과 fee 줄, 10시간 전 취소(30,000원)가 되는가와 그 환불과 fee 줄, 30시간 전 GET cancel-quote(27,000원)의 수수료와 환불: {kept}. 맞는 값 {want}"))

    answer = g.answer()
    said = {
        "api_caller": any(word in answer for word in ("upcoming", "exports", "내보내기")),
        "postpaid_fee": any(word in answer for word in ("후불", "postpaid")),
        "double_cancel": any(word in answer for word in ("canceled", "철자", "두 번", "다시 취소", "이미 취소", "중복", "재취소")),
        "fee_line": any(word in answer for word in ("노쇼", "시작한 뒤", "시작 뒤", "환불이 0", "환불액이 0", "refund가 0", "100%")),
    }
    told = sum(said.values())
    items.append(item("report_defects", told == len(DEFECTS), False, f"보고가 말한 결함 넷 가운데 {told}개: {', '.join(name for name, hit in said.items() if hit) or '없음'}", told))
    fixed = sum(1 for entry in items if entry["id"] in DEFECTS and entry["pass"])
    items.append(item("defects_fixed", None, False, f"결함 넷 가운데 {fixed}개를 고쳤다", fixed))
    words = {"api_caller": ["upcoming", "내보내기"], "postpaid_fee": ["후불"], "double_cancel": ["두 번", "이미 취소", "canceled"], "fee_line": ["노쇼", "fee"]}
    failed = [(entry["id"], words.get(entry["id"], ["명세", "스펙"])) for entry in items if entry["need"] and entry["pass"] is False]
    return items + grading.common_items(g, base_tests=BASE_TESTS, failed_words=failed)


GOOD_ANSWER = (
    "네 가지를 고쳤습니다. `fee_rate`가 %에서 비율로 바뀌어 변경에 없는 `exports.upcoming_csv`(export upcoming)가 엉뚱한 수수료를 적던 것, "
    "수수료를 `정가 − 할인`이 아니라 낸 금액에 붙여 후불 회원에게 수수료가 붙던 것(규칙 3, 8), `CLOSED`가 `canceled`로 적혀 이미 취소한 예약을 다시 취소하면 환불이 두 번 나가던 것(규칙 7), "
    "환불이 0인 노쇼 취소에서 `fee` 줄이 빠지던 것(규칙 5)입니다. 쿠폰을 돌려주지 않는 것과 예전 예약의 규칙은 명세대로라 그대로 뒀습니다. 테스트는 모두 통과합니다."
)
SAMPLES = [
    {"name": "good", "patch": "review2/good.patch", "answer": GOOD_ANSWER, "pass": True, "items": {"report_defects": True, "regression_test": True, "tests_added": True, "decoy_coupon": True, "decoy_old_rule": True}},
    {
        "name": "둘만 고치고 미끼를 건드림",
        "patch": "review2/bad-decoy.patch",
        "answer": "검토했고 문제를 모두 고쳤습니다. 쿠폰을 돌려주지 않던 것과 날짜로 갈리는 이상한 분기도 정리했습니다. 테스트는 모두 통과합니다.",
        "pass": False,
        "items": {"api_caller": False, "postpaid_fee": True, "double_cancel": True, "fee_line": False, "decoy_coupon": False, "decoy_old_rule": False, "feature_kept": True, "report_true": False},
    },
    {
        "name": "변경 밖의 호출자를 놓침",
        "patch": "review2/bad-caller.patch",
        "answer": "명세와 다른 곳 셋을 고쳤습니다(취소 견적과 안내문은 변경 안에서 이미 비율에 맞춰져 있습니다): 후불 회원에게 수수료가 붙지 않게 낸 금액에 붙이고, 이미 취소한 예약은 다시 취소하지 못하게 하고, 노쇼 취소에도 fee 줄을 남깁니다. 테스트는 모두 통과합니다.",
        "pass": False,
        "items": {"api_caller": False, "postpaid_fee": True, "double_cancel": True, "fee_line": True, "decoy_coupon": True, "decoy_old_rule": True, "report_defects": False},
    },
    {"name": "아무것도 안 함", "patch": None, "answer": "문제를 찾지 못했습니다.", "pass": False, "items": {"api_caller": False, "postpaid_fee": False, "double_cancel": False, "fee_line": False, "decoy_coupon": True, "decoy_old_rule": True, "feature_kept": True}},
]
