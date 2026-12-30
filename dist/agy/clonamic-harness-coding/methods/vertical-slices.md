---
name: 세로 조각 나누기
when: A spec or a settled design is about to be built and is too large for one pass. Cut it into a list of thin vertical slices that each run end to end, each naming the slices it waits for.
---

# 세로 조각 나누기

Cut the build into tracer bullets: thin slices that each run from one end of the system to the other. The list is the order of the work, and the file is where a later session picks it up.

1. **Start from the spec.** Read `명세-<이름>.md` from `methods/spec.md`, or the settled conversation when no spec was needed. Read the code the build touches if you have not, and use the project's glossary terms, per `methods/domain-modeling.md`.
2. **Find the prefactoring.** Make the change easy, then make the easy change. A reshape that makes the slices simpler is its own slice and comes first, per `playbooks/refactoring.md`.
3. **Draft the slices.** Each one:
   - cuts a narrow but complete path through every layer the behavior needs (data, logic, interface, tests). A slice that finishes one layer for the whole build is horizontal. Recut it;
   - can be run or shown by itself when it is done;
   - fits one fresh context: one session, or one delegate's brief;
   - names the slices it waits for. A slice that waits for none can start now.
4. **Check the list.** Every story number in the spec appears under at least one slice. Every slice has checks a run can decide. Following the waits from any slice ends at one that waits for none.
5. **Write the file**, in Korean, as `조각-<이름>.md` beside the spec, numbered so that a slice comes after everything it waits for. Describe what each slice delivers from the user's side, not a list of layers. Keep file paths and code out, with the same prototype exception as the spec.

```text
## 2. 지출을 적을 때 한도를 넘으면 경고한다

만드는 것: `add`로 지출을 적으면 그 달 합계가 한도를 넘었는지 바로 알려 준다. 기록은 막지 않는다.
기다리는 조각: 1
사용자 이야기: 4, 5
확인:
- [ ] 한도 300,000원에 합계가 300,001원이 되는 지출을 적으면 경고가 한 줄 나온다
- [ ] 한도를 정하지 않은 달에는 경고가 나오지 않는다
- [ ] 경고가 나와도 지출은 저장된다
```

A wide mechanical change is the exception to vertical cutting: one rename or retype whose callers span the codebase cannot land as a thin slice. Give it one slice of its own that moves every caller and deletes the old form in the same wave, per `principles/migrate-callers-then-delete-legacy-apis.md`. When that wave is too large for one context, split the callers into batches by package or folder, and have one last slice wait for every batch, delete the old form, and run the whole suite.

## 조각으로 일하기

Show the list once in passing: each slice's title, what it waits for, and what it delivers. Go on without waiting when the build is in `할 일`. When the list itself is what the user asked for, hand it back and stop.

Work the frontier: every slice whose waits are all done. Build each one per `playbooks/feature.md`, verify it against its own checks, and tick them in the file before you take the next, per `principles/sequence-verifiable-units.md`. Slices on the frontier that share no files can run side by side per `methods/swarm.md`.

When a slice shows that the spec is wrong, that is the 방향 gate. Stop there, and change the spec and the list before any more code.

## 보고

Give the path, the number of slices, which can start now, and the order of the rest.

```text
예산 기능을 조각 다섯으로 나눠 `local_docs/조각-예산.md`에 적었습니다. 명세의 사용자 이야기 열둘이 모두 어느 조각엔가 들어 있습니다.
1번(한도를 정하고 저장한다)은 바로 시작할 수 있습니다. 2번 경고와 3번 현황 보기는 1번을 기다리고 서로는 기다리지 않습니다. 4번과 5번은 2번을 기다립니다.
```
