---
name: 적대 검토
when: A change or a design needs someone trying to break it, as in an adversarial review, a stress test, a hunt for blind spots, or a contested design. Adversaries attack it, and only failures shown by a run are reported.
---

# 적대 검토

Adversaries try to break a change or a design. A finding survives only when a run proves it. Report the findings. Do not apply fixes.

Of the three reviews, this one runs the code. `methods/code-review.md` reads the diff against the repo's standards and the spec, and `methods/blast-radius.md` looks for what breaks outside the diff.

## 범위와 의도

The scope is what the user names. Otherwise it is the branch diff from its merge base with the base branch, through the working tree.

The intent is the user's goal. Read it from the `이해` and `할 일` lines of the 의도 줄. For a change this session did not write, add the commits and the pull request description. If the intent still reads two ways, that is the 해석 gate.

## 흩어 보낸다

A change confined to one spot does not earn a panel. Attack it yourself under the brief below, with the same proof rule.

For anything wider, seat three adversaries as delegates and start them together, per the 틀 잡기 and 내보내기 phases of `methods/arena.md` only. Each works in its own worktree, with the scope's uncommitted changes copied in. A code change runs in the 설계 slot, and a design in the 깊은 설계 slot. Run that slot several times. When the grade table gives the neighboring slot a different model, run one adversary there to mix viewpoints.

Give each adversary the scope, the intent, and this brief:

> Break this change. Prove each finding with a run against the real code: a failing test, a reproduction script, or command output that shows the wrong behavior. For a design or a plan, run a prototype or probe the current tree. Keep reproductions in your own worktree. Report each finding with a title, the exact command, the output it printed, and the output the intent requires. Leave out anything you did not run. That covers style, naming, structure, and risks that need a future change to matter. No findings is a valid result.

## 확인한다

Rerun each finding's command yourself. Keep a finding when the output shows the failure and the failure breaks the intent. Drop the rest. Merge findings that share a root cause.

Do not judge, pick, or graft as an arena does. Adversaries find different failures, so the result keeps every verified finding, not one adversary's list.

## 돌려주는 것

For each verified finding, give the command, its output, how it breaks the intent, and how many adversaries found it. Say that nothing survived when nothing did. Then say, for each adversary, how many findings you dropped and why. When you read the intent from commits or a pull request, say what you took it to be.

```text
검증된 문제는 둘입니다. 고치지는 않았습니다.
첫째, 빈 장바구니로 결제하면 500이 납니다. `pytest tests/repro_empty_cart.py`가 `KeyError: 'items'`로 실패합니다. 의도는 빈 장바구니에 안내 문구를 보여 주는 거였습니다. 셋 가운데 둘이 찾았습니다.
둘째, 쿠폰을 두 번 누르면 할인이 두 번 들어갑니다. `scripts/repro_double_coupon.sh`를 돌리면 10,000원짜리 주문에 2,000원 할인이 두 번 찍힙니다. 한 명이 찾았습니다.
버린 건 다섯입니다. 첫째 검토자의 넷은 다시 돌리니 재현되지 않았고, 셋째 검토자의 하나는 이름에 대한 의견이었습니다.
```
