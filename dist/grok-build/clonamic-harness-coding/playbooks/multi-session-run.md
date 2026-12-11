---
name: 여러 세션 운영
when: A build runs for hours across several delegated sessions, each on its own part in its own workspace, and every part must pass a review before it merges. Covers the resource budget, kickoffs written from the source, the fix and review loop with its stop rule, and closing sessions. Use `methods/swarm.md` instead when results come back once and nothing merges.
---

# 여러 세션 운영

You own the plan, the budget, every merge, and every session you start. Delegates build, review, and fix one part each. You run the checks that span the whole project and decide what merges. Work that one session can hold goes by its own playbook instead.

1. **Budget before you start anyone.** Read free disk, cores, memory, and how much of each model's usage limit is left. Measure what one full build and test of the project takes, and start only as many sessions as the budget holds side by side. Read free disk again after a cleanup: the system may keep deleted files in a local snapshot for a day. Keep the machine awake through an unattended run. Sleep stops every session.
2. **Write each kickoff from the source.** Follow `DELEGATING.md`, and give each part its own worktree or folder per `methods/swarm.md`. For every expected value in the spec, quote the source it comes from: the standard, the upstream document, the user's words. Mark a value you inferred as yours. When a behavior splits into classes, list the classes and require at least one test case in each. A property test must first fail on the code before the fix. One that passes on both only restates the implementation.
3. **Keep the heavy runs with you.** A delegate runs the narrow checks for its own part. The full build and test run once, by you, before each merge. Every session uses the same toolchain and build settings. No session checks out an old commit in a build folder that others share.
4. **Review every part before it merges.** A fresh delegate in the 설계 slot, not the one that built the part, reviews it per `methods/code-review.md` against the spec and its sources. It reproduces each finding with a test or a command. The builder's own checks passing is not a review. When reviewers disagree, settle it from the source text, not by count.
5. **Loop fix and review until the stop rule.** Each fix round goes to a delegate per `DELEGATING.md`, with the findings. Merge when a review finds no high-severity defect and your full run passes, and record what is left as follow-up items. When two rounds in a row do not lower the count of findings, stop that loop. Settle the disputed findings from the source, then give one more round to a fresh delegate. If the count still does not fall, stop at the 방향 gate.
6. **Close sessions as you go.** Stop a session as soon as you will not send it another directive per `DELEGATING.md`. After each merge, remove that part's worktree and build output, and read free disk again.

## 보고

Say what merged, what is still in the loop and at which round, and what each session used next to what it produced. Name the follow-up items and anything held at a gate.

```text
모듈 다섯 가운데 셋을 합쳤습니다. 둘은 아직 고치는 중이고, 그중 하나는 세 바퀴째입니다.
합친 셋은 마지막 검토에서 높음 결함이 없었고 전체 시험이 통과했습니다. 남은 중간·낮음 결함은 후속 과제로 적었습니다.
세 바퀴째인 모듈은 지적 수가 두 바퀴 연속 줄지 않아, 검토끼리 엇갈린 두 건을 원문으로 먼저 판정하고 새 세션에 맡겼습니다.
세션은 아홉 개를 띄웠고 지금 둘이 열려 있습니다. 사용량은 한도의 40%쯤이고 디스크 여유는 49GB입니다.
```
