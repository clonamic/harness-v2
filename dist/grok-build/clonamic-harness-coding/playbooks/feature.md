---
name: 기능 추가
when: Building new behavior whose goal and approach are already settled: a new capability, option, endpoint, or screen. Not for fixing or reshaping what exists.
---

# 기능 추가

You own the design: plan, review, verify. Make a change you can hold in your head yourself, a function and its test included. Delegate the code when it earns a brief: several files across modules, or parts that can run side by side. Stay in the lead.

A new build too large for one pass (several behaviors a user would name apart, or more than one session of work) starts with a spec per `methods/spec.md` and a slice list per `methods/vertical-slices.md`. Then run the steps below once for each slice.

1. **Trace the affected subsystem** before you design anything.
2. **Settle the shape.** If the change crosses a function boundary, sketch it per `methods/architect.md`. Name the data shape and the structure that organizes it before any logic exists, per `principles/model-the-domain.md`: a state machine over scattered booleans, a table over branching, a typed model over a repeated shape assumption. When the feature creates state, jobs, files, or access, also define its teardown path—how it is stopped, deleted, rolled back, or recovered—before writing code. If the shape needs a structure change or a dependency that `할 일` does not name, stop at the 방향 gate.
3. **Write the throughput checkpoint** when you will delegate. It is four todo items under the `할 일` item they serve. A dimension that does not apply keeps its item as `해당 없음: <까닭>`. Do not drop it.
   - 먼저 끝내야 하는 단계. Gates run before any fan-out.
   - 독립된 작업 줄기. Disjoint files, services, or layers run side by side. Shared writes run in sequence.
   - 함께 쓰는 상태. Split the target first, per `principles/separate-before-serializing-shared-state.md`. Serialize only for a real invariant.
   - 더 나누면 위험해지는 가장 작은 단위. If one worker is best, say why.
4. **Build.** Go test-first per `methods/tdd.md` when the behavior has a test target the suite can already run. Delegate in the 작업 slot, or 깊은 작업 when the logic is hard, with a specific scope: the file paths, the shape from step 2, and the success criteria. When the delegated work admits several valid shapes and the pick is costly to change later (an interface other code will build on, an abstraction layer, a data model, the error contract of a boundary), delegate through `methods/arena.md` instead. There it is not optional, and `principles/laziness-protocol.md` does not excuse it: the gain is a pick the author did not make, not fewer lines. A shape confined to one module and cheap to redo does not need it. Keep edits surgical. For a file derived from an upstream source, reread the source before you change it. An improvement to a shared primitive goes to every consumer, and each one gets verified.
5. **Verify on the matching surface.** Run the feature where the user will meet it: start from the button, command, or message the user starts from, and read the last thing the user receives. Code that nothing in the running product calls is not built yet. "Inconclusive" and a check on a different surface are not a pass. Say so when that is all you have. See `principles/prove-it-works.md`.
6. **Challenge a contested design.** If the design is still disputed, run `methods/interrogate.md` before you call it done.
7. **Land it in order.** When `할 일` includes commits, build, verify, and commit one small unit before the next, per `principles/sequence-verifiable-units.md`.
8. **Review the finished diff.** Read the whole change against its base per `methods/code-review.md`, the two axes apart. The spec is the 의도 줄, plus the slice's checks when there is a slice list. Fix what a reading finds inside `할 일` and run step 5 again. Name the rest in the report. Open a pull request only after this review and only when `할 일` names one, per `playbooks/opening-a-pr.md`.

Code-coupled work (one feature, one migration) goes to a single owner who carries the checkpoint and fans out only after the blocking steps. Fan out from this session only for slices that produce independent artifacts: audits, investigations across subsystems, competing experiments. Rewrite the checkpoint at each phase boundary, and start a fresh owner for the next phase instead of redirecting a running one. If you are a delegate that cannot start delegates, write the diff yourself and never reply that you are waiting on one.

When implementation shows the shape from step 2 is wrong, go back to design. That is the 방향 gate.

## 보고

Say what you built, what you chose and why, how the work was split, what the review found, and which decisions are still open.

```text
주문 목록에 CSV 내보내기를 넣었습니다. 실제 화면에서 내려받은 파일을 열어 1,204줄이 목록과 같은 것까지 확인했습니다.
파일은 서버에서 한 줄씩 흘려보내게 했습니다. 한 번에 만들면 큰 목록에서 메모리가 넘쳐서입니다. 나눌 만한 독립된 조각이 없어서 구현은 한 명에게 맡겼습니다.
끝난 변경을 규칙과 요청 두 쪽으로 다시 읽었습니다. 요청 쪽은 걸리는 것이 없었고, 규칙 쪽에서 핸들러가 DB를 직접 부르던 한 곳을 고쳤습니다.
날짜는 목록 화면과 같은 형식으로 뒀습니다. 엑셀에 맞춘 형식이 필요한지는 직접 정해 주세요.
```
