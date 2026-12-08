---
name: 지표 끌어올리기
when: One measurable thing must keep improving toward a target over many attempts, such as a latency, a bundle size, or a pass rate. The loop is one change, one measurement, keep or revert.
---

# 지표 끌어올리기

You own the metric and the integrity of the experiment. A one-off fix belongs to `playbooks/bug-fix.md` or `playbooks/perf-issue.md`. This is the loop.

One change, one measurement, keep or revert. Never stack untested changes, and never claim a win from reading code (`principles/prove-it-works.md`).

1. **Ground the workload before the metric.** Trace the target. Name the realistic workload dimensions that can move the result: data size, history, state, concurrency. Pick a case that reproduces the user's complaint. If none does, fix the reproduction before you climb. Then fix one metric, the direction that counts as better, and a stop predicate you can check. The predicate pairs a target with a floor on attempts, so a lucky early win cannot end the run: "at least 50% better than baseline and at least 10 iterations". Use the user's numbers when given. Otherwise put yours in the 의도 줄 as `가정`. Write "받아들인 수정마다 로컬 커밋" into `할 일`, so the one start confirmation covers the checkpoints.
2. **Build the harness, prove it is sensitive, then freeze it** (`principles/build-the-lever.md`). Run contrasting realistic workloads. The target case must reproduce the symptom, and the easier cases must separate as expected. If the harness cannot tell them apart, revise the workload or the metric. Vet it per `methods/benchmark-checklist.md` before you freeze it. Make it print its error count and a count of the work done, so every later measurement shows that the work ran and did not fail. Once frozen, one repeatable command emits the metric, sampled enough to clear the noise: a median of N, not one run. Before any change, record the baseline and a green run of the regression gate, the tests that must keep passing.
3. **Open the decision log** per `methods/show-me-your-work.md`, one row per attempt. The row carries the hypothesis, the change, the metric before and after with the delta, the gate result, and the verdict: kept or reverted. Read the log before each attempt. Keep it out of the per-fix commits.
4. **Ground each hypothesis in the model from step 1.** It names a specific mechanism ("defer X off the boot path because it blocks first paint"), not "try memoizing something". For a performance metric, order the hypotheses by the mantras in step 2 of `playbooks/perf-issue.md`. Borrow their order only, not that step's stop rule.
5. **Loop, one hypothesis per iteration.**
   - Make the change yourself when it is confined to one spot. Delegate a wider one in the 깊은 작업 slot with a tight scope, so the loop does not fill your context (`principles/guard-the-context-window.md`). When several independent hypotheses are live, run them as parallel delegates, each in its own worktree (`principles/separate-before-serializing-shared-state.md`).
   - Measure before and after with the frozen harness, and run the regression gate.
   - Accept only when the metric moves past the noise and the gate stays green. Otherwise revert the change in full. A tweak that "might help" is not kept.
   - Checkpoint each accepted fix, so a later reject reverts cleanly. That is one local commit per accepted fix, staging only the files you changed (`git add <files>`, never `-A`). When the user struck the commits from `할 일`, save each accepted fix as a patch file beside the log instead.
   - Log the row either way, kept or reverted.

   Each iteration ends in a check before the next begins (`principles/sequence-verifiable-units.md`). For an unattended run, borrow only the waiting rule in step 2 of `playbooks/autonomous-run.md`, not its stop rule.
6. **Push past the first plateau.** After several rejects in a row, pivot to another category, combine near-misses, re-read the source, or try something more radical before you conclude the hill is climbed. An idea that needs a structure change or a dependency that is not in `할 일` stops at the 방향 gate. Correctness and simplicity outrank the number. Revert a win that breaks behavior, and keep a simplification that holds the number (`principles/laziness-protocol.md`).
7. **Stop** when the predicate is met, or when the remaining ideas are marginal and not worth their cost. Do not relax the predicate to meet it, and do not quit while cheap untried hypotheses remain. If you are stuck, say so instead of spinning.
8. **Hand off.** Open a pull request only when `할 일` names one, per `playbooks/opening-a-pr.md`, with the accepted commits stacked in the order they landed.

## 보고

Give the metric and the target, baseline to final with the percent change, how many iterations ran and how many were kept, each accepted fix in one line, where the log is, and what you left untried.

```text
첫 화면이 뜨는 시간을 2.4초에서 1.1초로 줄였습니다. 54% 빨라져서 목표였던 50%를 넘겼습니다.
12번 시도해서 3번을 남기고 9번을 되돌렸습니다.
남긴 건 셋입니다. 폰트를 미리 불러오게 했고, 분석 스크립트를 첫 화면 뒤로 미뤘고, 쓰지 않는 아이콘 묶음을 뺐습니다.
시도 기록은 `local_docs/decisions-first-paint.tsv`에 있습니다. 이미지 크기를 서버에서 줄이는 방법은 해 보지 않았습니다.
```
