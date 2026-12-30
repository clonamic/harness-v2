---
name: 성능 문제
when: Something is slow or heavy and the user wants it fixed once, with a before and after number. Every fix ties to a measurement, not to a reading of the source.
---

# 성능 문제

You own the measurement story: plan, review, and verify the numbers. Tie every fix to a measurement. Reading the source is not measuring.

1. **Capture a baseline.** Trace the slow path on the surface where the user feels it, with the tools this session has. Vet the baseline, and every later number, per `methods/benchmark-checklist.md`.
2. **Ground the hypotheses.** Trace the code, and never claim a ceiling you did not run. Try the performance mantras in order, cheapest first, and stop at the first one that meets the target:
   1. Don't do it. Stop work whose result nothing uses, rather than making it cheaper.
   2. Do it, but don't do it again.
   3. Do it less.
   4. Do it later.
   5. Do it when they're not looking.
   6. Do it concurrently.
   7. Do it cheaper.
3. **Plan the fix from the trace.** If it crosses a function boundary, sketch it first per `methods/architect.md`. If it needs a structure change or a dependency that is not in `할 일`, stop at the 방향 gate. A fix confined to one spot you make yourself. A larger one you delegate in the 깊은 작업 slot with a specific scope. Verify each attempt before you try the next, per `principles/sequence-verifiable-units.md`.
4. **Measure again and compare.** Capture the post-fix trace the same way as the baseline. Compare the two artifacts with a script, such as loading both into sqlite and diffing, not by eye. "Inconclusive" and a number from a different surface are not a pass. Say so when that is all you have.
5. **Hand off.** Open a pull request only when `할 일` names one, per `playbooks/opening-a-pr.md`, and cite the measurement in it.

For sustained improvement against a metric, not one fix, use `playbooks/hillclimb.md`.

## 보고

Give the baseline, the number after the fix, the difference, and where the traces are.

```text
주문 목록이 뜨는 시간을 1.8초에서 0.6초로 줄였습니다. 양쪽 7번씩 잰 중앙값입니다.
원인은 주문마다 고객 정보를 따로 조회하던 거였고, 한 번에 묶어 가져오게 바꿨습니다.
고치기 전과 후의 트레이스는 `tmp/perf/`에 있습니다.
```
