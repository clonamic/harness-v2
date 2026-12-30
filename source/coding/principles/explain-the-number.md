---
name: 숫자를 설명한다
when: Before you measure, and before you trust, report, or act on a number you measured (a speedup, a regression, a throughput, a latency, an eval result). Name what limits it, and rule out that it measured something other than the work.
group: 검증
---

# 숫자를 설명한다

A measured number counts only when you can say what limits it and what else it could be measuring.

- Write the decision before you run. Name the result that would change it, and the noise floor. Stop when the run-to-run spread is larger than the effect.
- Ask "why not double?" Name the resource or code path that bounds the result, from a profile or counters taken during a run. A guess from reading the code is not a limiter.
- List what else the number could be measuring (errors, skipped or cached work, code that never ran, an untuned side, noise, a piece too small to matter) and rule out each one with evidence.
- Keep the run count, the spread, and the limiter with the number.

For a performance number, follow `methods/benchmark-checklist.md`. For an eval result, ask whether every run did the task, whether the gap holds across trials and models, and whether the scenario matters.

```text
목록 불러오기가 420ms에서 180ms로 줄었습니다. 10번씩 쟀고 흔들림은 15ms 안쪽입니다. 캐시가 대신 답한 게 아닌지는 캐시를 끄고 다시 재서 확인했습니다. 남은 180ms는 대부분 DB 왕복 한 번이라, 더 줄이려면 쿼리를 바꿔야 합니다.
```
