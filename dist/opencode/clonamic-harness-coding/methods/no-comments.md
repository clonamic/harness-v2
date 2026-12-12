---
name: 주석 걷어내기
when: A large diff is about to go to review, or the user asks to clean up the comments in a diff. A fresh delegate deletes every comment that narrates or excuses the code, and you fix the code those comments were covering for.
---

# 주석 걷어내기

A delegate that did not write the code hunts the comments. You act on what it finds. Defer to its fresh view.

## 범위

The files or the diff the caller names. Otherwise the current diff against the base branch, `main` by default, including the working tree.

## 단계

1. **Start the hunter.** For a diff of a few files, read `methods/no-comments/brief.md` and do the hunt yourself. Otherwise use one delegate in the 설계 slot. Its kickoff gives the scope and tells it to read `methods/no-comments/brief.md` in full, by absolute path. Do not restate the brief's rules.
2. **Inspect its report and its diff.** Reject the report for any application-code edit, scope escape, deletion that the keep list protects, `MUST KILL` with a misstated reason, or flag that treats kept intentional code as guilty.
   - A reshape flag on a surprise in our own code stays actionable. Do not restore that comment.
   - A keep survives only with proof that it is about something we cannot change. Restore a deletion only with the exact exception and proof inside the scope.
   - Audit the lint and type suppressions in scope that it missed. A suppression of a correctness or safety rule stays an actionable `MUST KILL`.
   - Before you accept a thin kill or keep on `IMPORTANT` or `do not remove`, trace its symbol or read its history per `methods/why.md`. An ambiguous kill stays deleted. A keep that is refuted or still ambiguous gets deleted.
   - Revert a rejected report and rerun once with a fresh delegate, naming the failure. If you reject the second, report it open and call the run failed.
3. **Fix the trivial flags yourself**: delete a dead path, drop a parameter, use the real API. If a fix needs a new shape, sketch once per `methods/architect.md` for the accepted set and the code around it, and stop at the sketch. A shape that is a structure change outside `할 일` is the 방향 gate.
4. **Implement the smallest root-cause fix inside the scope.** Remove every workaround the flags named. If the root cause is out of scope, land the smallest in-scope fix and report the rest as open. `principles/fix-root-causes.md` and `principles/redesign-from-first-principles.md` guide the intent only. Neither lets you widen the scope or fix instances outside it. Never bolt on a symptom guard.
5. **Handle constraint comments**: `do not remove`, `do not change wording`, `talk to X before changing`. A keep about something we cannot change stays. For the rest, name the cheapest in-scope encoding: a type, a runtime check, a test, or a lint rule. Encode it and then delete the comment when `할 일` covers the encoding. Otherwise delete the comment, report the constraint as unenforced, and name the encoding that would hold it.

## 보고

Give the deletion count, the comments you restored, any rerun, any sketch, the fixes, the constraints you encoded, the constraints left unenforced with the encoding that would hold each, and other open work.

```text
주석 41개를 지웠고 2개는 되살렸습니다. 되살린 둘은 결제사 API가 강제하는 호출 순서를 설명하는 주석입니다.
주석이 가리던 코드 세 곳을 고쳤습니다. 쓰이지 않는 재시도 경로를 지웠고, `# type: ignore` 둘은 타입을 바로잡아 없앴습니다.
"이 순서를 바꾸지 말 것"이라는 주석은 지웠는데, 그 제약을 지켜 주는 장치는 아직 없습니다. 순서를 확인하는 테스트 하나면 지킬 수 있습니다.
```
