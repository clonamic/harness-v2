---
name: 반복 실수 막기
when: The user asks to stop agents repeating mistakes in this repo, or to make a corrected mistake impossible. A repo-wide pass that finds the mistake classes in the history and enforces each with architecture, then types, then a lint, then a test, with docs last.
---

# 반복 실수 막기

The user keeps correcting agents in this repo for the same mistakes. Change the repo so the next agent cannot make them.

Assume every contributor is an agent that sees only the files it opened, copies the nearest example, and takes the shortest path that compiles. Design the repo so a change that looks right from one file is right for the whole repo.

## 실수의 갈래를 찾는다

Read recent commits, reverts, review comments, the agent instruction files, and comments that explain workarounds. Group the mistakes into classes. A class counts once it has happened twice.

This is reading, so do it before the 의도 줄. `할 일` then names each class you will fix. Where the level you picked below is a structure change or needs a new dependency, `할 일` says so and the start confirmation covers it. One that turns up later is the 방향 gate.

## 통하는 가장 높은 단계에서 고친다

1. **Architecture removes it.** Give each piece of state one owner and each task one supported way. Hide internals so the wrong import fails. Replace hand-synced lists with one source of truth. Delete old ways and dead code an agent would copy.
2. **Types forbid it**, so the bad state cannot be written. When bad code still compiles, add a lint or CI check whose error names the file, type, or function to use instead. When the pattern is already common, fail only when a change adds more.
3. **A test catches it.** Fix or delete any test that still passes when the behavior it checks breaks, or that fails when only the internals change. See `principles/test-behavior-not-implementation.md`.
4. **Docs and agent rules come last**, only for judgment calls. Nothing fails when an agent skips them.

## 고치고 증명한다

Fix the most frequent classes first, one change each, and one commit each when `할 일` includes commits. Prove that each new check fails on a real past mistake. The same command runs locally and in CI. An exception goes on the offending line with a reason, an expiry date, and a person's approval.

## 규칙 표

The project's agent instruction file keeps a table that pairs each rule with what enforces it. Drop a rule once its mistake cannot happen.

Edit that file only when `할 일` names it, or when the user said the rule holds from now on in words like "앞으로 항상". Otherwise put the rows in the report for the user to place.

When the user corrects you, fix the mistake. The correction holds for this session, so it becomes a row only on the condition above. When its rule is already in the table and nothing enforces it, that is a repeat. Fix it at the highest level that works when `할 일` covers it. Otherwise name the fix in the report.

## 보고

Give each class with its evidence, the level you picked, and why a higher level did not work.

```text
되풀이된 실수 셋 가운데 둘을 막았습니다. 하나는 구조를 바꿔야 해서 결정을 기다립니다.
날짜를 문자열로 넘기는 실수는 타입으로 막았습니다. 지난달에 되돌린 커밋의 코드를 넣어 보니 이제 컴파일이 안 됩니다.
내부 모듈을 직접 가져다 쓰는 실수는 린트로 막았습니다. 같은 패키지 안이라 타입으로는 막을 수 없었습니다. 오류 문구가 대신 쓸 함수 이름을 알려 줍니다.
설정 목록 두 벌을 손으로 맞추는 실수는 목록을 하나로 합쳐야 없어집니다. 파일 구조가 바뀌는 일이라 손대지 않았습니다.
```
