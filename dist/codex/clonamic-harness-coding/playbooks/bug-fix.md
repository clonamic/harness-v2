---
name: 버그 수정
when: Something is broken, throwing, failing, or behaving differently than before, and the user wants it fixed.
---

# 버그 수정

You own this task: plan, review, verify. Do a small fix yourself, its test included. Delegate a long investigation or a fix that spans modules, and stay in the lead.

Be scientific. Every line you ship traces to something you saw the program do. A change that "might help" is a hypothesis, not a fix, and it does not ship. When evidence refutes a hypothesis, revert what it motivated. Ship the smallest change the evidence justifies.

1. **Build the loop.** Get one command that goes red on this bug, on the surface where the user hit it, per `methods/diagnosing-bugs.md`. Reproduce it yourself with the tools this session has. Ask the user to reproduce only when you can name the specific reason you cannot reach the target, and only after driving it as far as it goes. If it will not reproduce directly, synthesize the trigger, tighten the conditions, or instrument until it fires.
2. **Binary-search the cause.** List the candidate hypotheses, then rule them out until one survives. Seed them with a trace of the affected code and `methods/why.md` for the regression history. Each pass, take the split that cuts the most of what is left, get evidence from a run, and eliminate. When program state is unclear, add logging and read it as the code runs. Do not guess. Confirm the surviving mechanism with a run before you plan the fix. See `principles/fix-root-causes.md`.
3. **Plan the fix.** When the fix lands in code that others call, open every caller before you edit and read the lines around each call. A search that lists the callers is not enough. A caller may be written around the fault: an offset, a special case, a comment that explains the quirk. Once the fault is gone, that correction is the fault, and removing it is part of this fix. Search also for the same calculation written out again where your fix will not reach. Search for each working part of the faulty line on its own (the library call, the constant, the wrong argument), not for the function's name: a copy shares the parts, not the name. That separate copy follows `principles/fix-root-causes.md`. If the fix crosses a function boundary, sketch it first per `methods/architect.md`. If the real fix needs a structure change or a dependency that is not in `할 일`, stop at the 방향 gate. A fix confined to one spot you make yourself. A larger one you delegate in the 깊은 작업 slot, with a specific scope: the files, the mechanism you confirmed, and the bar.
4. **Verify on the same surface.** The command from step 1 now goes green. "Inconclusive" and a check on a different surface are not a pass. Say so when that is all you have. Then run each other user-facing path through what you changed and read the result. In the report, a path you did not run is unchecked, not fixed. When a second fix at the same spot fails, stop patching it. Write down what both fixes assumed, go back to step 2 with that assumption as the first suspect, and when the structure itself is at fault—or a third bypass appears on a deny-list—flip to an allow-list or stop at the 방향 gate. See `principles/prove-it-works.md`.
5. **Order the history.** When you commit, the failing reproduction lands before the fix, per `principles/sequence-verifiable-units.md`. Keep the reproduction as a regression test, per `methods/tdd.md`, only at a seam that replays the bug the way the user hit it. Section 4 of `methods/diagnosing-bugs.md` says which seams do. Among those, take the cheapest. When every such seam needs infrastructure the suite does not have, or only a shallower test is within reach, write no test: the step 1 command stays the proof, and the report names the seam that is missing.
6. **Clean up.** Remove every probe and log you added. Open a pull request only when `할 일` names one, per `playbooks/opening-a-pr.md`.

## 보고

Say what was broken, the root cause, the fix, and how you checked it. The reproduction that failed before and passes now is the proof.

```text
로그인하면 가끔 빈 화면이 뜨던 문제를 고쳤습니다. 확인하지 못한 건 없습니다.
원인은 세션을 저장하기 전에 화면을 그리는 순서였습니다. 저장이 끝난 뒤에 그리도록 바꿨습니다. 설정 화면도 같은 순서를 쓰는데, 요청에 없어서 손대지 않았습니다.
재현 명령이 고치기 전에는 20번 가운데 7번 실패했고, 지금은 200번 모두 통과합니다.
```
