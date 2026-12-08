---
name: 목표 상태로 곧장 간다
when: Running a planned rewrite or migration that has explicit phase boundaries. Converge on the target design, and do not write throwaway compatibility code to keep every intermediate step working.
group: 핵심
---

# 목표 상태로 곧장 간다

Optimize for the intended end state you can verify, not for smooth intermediate states. Keeping every step fully stable breeds temporary compatibility code, and that code becomes long-lived debt.

- End-state integrity comes before transitional stability.
- Intermediate breakage is acceptable when it is planned, scoped, and reversible.

Guardrails:

- Use this only for a planned rewrite or migration with explicit phase boundaries.
- Declare in the plan where temporary breakage is allowed.
- While migrating, keep the high-signal checks running for the areas you are touching.
- At the end of the plan, require full static and runtime verification.

```text
3단계 끝에서 전체 검사를 돌렸고 통과했습니다. 2단계 동안은 옛 설정 형식을 읽는 테스트 넷이 깨져 있었는데, 계획에 적어 둔 구간이라 호환 코드를 만들지 않고 지나갔습니다.
```
