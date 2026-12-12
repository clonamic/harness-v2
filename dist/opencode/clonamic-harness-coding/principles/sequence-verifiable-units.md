---
name: 확인할 수 있는 단위로 나눠서 간다
when: Multi-step work (a sweep, a migration, a run of similar edits) and the order of commits and pull requests. Split it into small units that each end in a check, and pass each check before starting the next.
group: 검증
---

# 확인할 수 있는 단위로 나눠서 간다

Order the work as small units that each end in a state you can check. Do not advance until the current one is green.

- In a sweep, a migration, or a run of similar edits, each unit is a bracket: known-good state, one change, run the check, proceed. Run the per-unit check even when a tool makes the edits.
- Deliver in the order that proves the work: the failing test, then the fix. The subtraction, then the reshape. The baseline, then the treatment.
- When you commit, each commit lands on its own.

```text
파일 31개를 모두 옮겼고 테스트는 통과합니다. 모듈 여섯으로 나눠서 하나를 바꿀 때마다 그 모듈의 테스트를 돌렸습니다. 넷째에서 한 번 실패해서 거기서 고치고 넘어갔습니다.
```
