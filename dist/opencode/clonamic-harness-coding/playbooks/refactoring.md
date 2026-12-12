---
name: 리팩터링
when: Changing structure while behavior stays the same, at focused-to-medium size: a rename, an extraction, a module move, a simplification.
---

# 리팩터링

You own the contract. The structure changes. The behavior does not. A feature adds behavior and a bug fix corrects it. This does neither.

If the cleanup uncovers a missing feature or a real bug, do not fold it in. Finish the structural change against the pinned contract and name the finding in the report. A redesign that changes behavior is a different task: stop at the 방향 gate, and build it per `playbooks/feature.md` if the user picks it. Large or cross-cutting structural work goes to `methods/figure-it-out.md`. When the user asks what is worth reshaping and has no target yet, start with `methods/architecture-review.md`.

1. **Pin the behavior first.** Trace the affected code to learn its contract. Then capture current behavior in a characterization test, a snapshot, or an equivalence harness before any structure moves. An area with no coverage gets its pin before you touch it. A type check and a lint run are not a pin.
2. **Name the structure the code is missing**, per `principles/model-the-domain.md`. Boring code stays when its shape is already clear and local. The reshape must delete branches or invalid states, not add indirection.
3. **Name the target shape.** State the module layout, types, and call graph you would build today, per `principles/foundational-thinking.md` and `principles/redesign-from-first-principles.md`. If the target crosses a function boundary, sketch it per `methods/architect.md` before the move.
4. **Subtract before you add.** Delete dead code, collapse one-caller wrappers, drop redundant validators, and remove orphan references before the new shape comes in, per `principles/subtract-before-you-add.md`. Ship the smallest change that reaches the target, per `principles/laziness-protocol.md`. A cleanup that only "might help" gets reverted.
5. **Move in small steps that keep the pin green.** For an API reshape, migrate every caller and delete the old API in the same wave, per `principles/migrate-callers-then-delete-legacy-apis.md`. No compatibility shims and no parallel old and new paths. Check every rename against the actual files: renames silently miss usages in strings, prose, and back-references. A move confined to one spot you make yourself. Delegate edits that span files in the 작업 slot, or 문서·대량 반복 when they are purely mechanical, with a specific scope: the file paths, the names being moved, and the behavior to hold.
6. **Prove behavior is unchanged** on the real artifact, not by "it compiles", per `principles/prove-it-works.md`. For a larger reshape run an equivalence check: a script that diffs old output against new, a recorded baseline replayed on the new code, or a smoke run on the surface the user sees.
7. **Confirm it is worth keeping.** The measure is lower reader load, per `principles/minimize-reader-load.md`. Revert any step that does not lower it somewhere. If the whole reshape fails that test, stop at the 방향 gate and recommend dropping it. Do not ship it because it was asked for.
8. **Land it in order.** When `할 일` includes commits: the subtraction, then the reshape, then follow-on cleanup, each green before the next, per `principles/sequence-verifiable-units.md`. Open a pull request only when `할 일` names one, per `playbooks/opening-a-pr.md`.

## 보고

Say what structure changed, the pin you held it against, the equivalence proof, where reader load dropped, and what you reverted. State that no behavior changed.

```text
결제 모듈의 상태 처리를 상태 기계 하나로 모았습니다. 동작은 바뀌지 않았습니다.
옮기기 전에 주문 38건의 입력과 출력을 기록해 뒀고, 옮긴 뒤에 같은 38건을 다시 돌려 모두 같은 것을 확인했습니다.
서로 맞춰야 하던 불리언 넷과 분기 열한 곳이 없어졌습니다. 로깅 정리는 읽기가 쉬워지지 않아서 되돌렸습니다.
환불 금액의 반올림이 틀려 보이는 곳이 하나 있습니다. 동작이 바뀌는 일이라 손대지 않았습니다.
```
