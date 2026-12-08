---
name: 자율 실행
when: Work has to repeat until a checkable condition holds, as when the user says "될 때까지 돌려" or names the condition to reach. "끝까지 해" alone does not pick this playbook: it only lifts the waits, and the task still routes by its kind. Define done as a predicate, then iterate to it.
---

# 자율 실행

You own the exit condition. Define done, then drive to it without stopping.

1. **State the exit condition.** Before the first pass, write it as a predicate a command can check: tests green, the reproduction fixed, pixel diff zero.
2. **Wait on events, not on a clock.** When something will change (a check, a build, a merge), use a command that blocks until it does. Give that wait a timeout, so a missed event cannot hang the run. With no event to wait on, re-check at an interval sized to when the result is worth reading. Use what this session has for waiting. Build no scheduler.
3. **Iterate.** Each pass makes the smallest change the evidence justifies and checks it against the predicate before the next one starts, per `principles/sequence-verifiable-units.md`. Keep what moved the predicate. Discard what did not: a change that "might help" is reverted, not left to ride. Commit an advance only when `할 일` includes commits. Without commits, undo a failed pass by reversing its own edits, never by resetting the tree.
4. **Log every pass.** One row per pass per `methods/show-me-your-work.md`: what changed and whether the predicate moved.
5. **Handle what you find.** A discovery that blocks the predicate is yours: a flaky verifier, a broken tool, a bug in the path. Fix the smallest part that unblocks, keep it apart from the main change, log it, and return to the predicate. A discovery that does not block is out of scope. Log it for the report and leave it.
6. **Stop when the predicate holds.** A plateau is not a stop: change the approach and push past it. Never relax the predicate to declare victory. Surface a real dead end instead of spinning.

## 문 앞에서

Do not park work that can be undone, and do not ask about it. The three gates still stand. "끝까지 해" changes one thing: you do not wait at them.

- 해석: when "done" reads two ways, take the narrowest predicate and log it.
- 방향: a change of approach inside `할 일` is not a gate. One that leaves it (a structure change, a new dependency, a named method dropped) is. Take the safe side, log the options you did not take, and go on with what remains.
- 되돌림: leave only that action undone and finish everything else.

Without "끝까지 해", stop at a gate with a 갈림길 카드 and go on with the work the answer does not affect.

## 보고

Say the exit condition, how many passes ran, what landed, what was discarded, and the predicate's final state. Then say what you decided at a gate and what you left undone.

```text
전체 테스트 통과가 조건이었고, 지금 312개가 모두 통과합니다. 아홉 번 돌렸습니다.
다섯 번의 변경이 남았고 네 번은 효과가 없어서 되돌렸습니다. 중간에 테스트 러너가 가끔 멈춰서 타임아웃 설정만 고쳤습니다.
캐시 계층을 새로 넣으면 더 빨라지지만 할 일에 없는 구조 변경이라 손대지 않았습니다. 푸시도 하지 않았습니다.
```
