---
name: 몇 번을 돌려도 같게 만든다
when: Designing a command, a lifecycle step, or a processing loop that can crash, restart, or be retried. Make it reach the same end state however many times it runs and wherever the last run stopped.
group: 구조
---

# 몇 번을 돌려도 같게 만든다

Design every state-changing operation to converge on the correct state, however many times it runs and wherever the previous run stopped.

- Derive each step from the state that exists, not from what the previous run meant to do. Read the current state, compare it with the goal, and apply only the difference.
- Whatever a run leaves behind (a lock, a temporary file, a half-written record, a claimed job) must be recognizable as stale by the next run, on evidence that holds wherever the previous run could have stopped.
- Write to a temporary path and rename it into place.

The test: what happens if this runs twice? What if the previous run crashed at each possible point? If the answer depends on what was left behind, add a reconciliation step.

```text
설치 명령을 중간에 끊고 다시 돌려도 끝 상태가 같습니다. 지난번에 어디까지 했는지 기억하지 않고, 지금 상태를 읽어서 목표와 다른 것만 고치게 했습니다.
```
