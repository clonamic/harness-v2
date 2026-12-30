---
name: 코드 검토
when: Reviewing a branch, a pull request, or work in progress against a fixed point. Two readings reported apart: whether the diff follows this repo's documented standards, and whether it matches what was asked for.
---

# 코드 검토

A two-axis reading of the diff between a fixed point and now.

- **Standards**: does the code follow this repo's documented coding standards?
- **Spec**: does the code do what the spec asked?

A change can pass one and fail the other. Code that follows every standard can implement the wrong thing, and code that does exactly what was asked can break the project's conventions. Reporting the axes apart stops one from masking the other.

Of the three reviews, this one only reads. To break the change with runs, use `methods/interrogate.md`. For what it breaks outside the diff, use `methods/blast-radius.md`.

## 1. 기준점을 정한다

The fixed point is whatever the user named: a commit, a branch, a tag, `HEAD~5`. With none named, use the merge base with the base branch and say so.

Fix the diff command once. `git diff <fixed-point>...HEAD` compares against the merge base. When the work is not committed yet, compare the working tree instead: `git diff $(git merge-base <fixed-point> HEAD)`. List the commits with `git log <fixed-point>..HEAD --oneline`.

Before you go on, confirm the fixed point resolves (`git rev-parse <fixed-point>`) and the diff is not empty. A bad ref or an empty diff should fail here, not inside two delegates.

## 2. 명세를 찾는다

Look in this order.

1. The 의도 줄, when the diff is this session's work. `할 일` and `하지 않을 일` are the spec. When the work was cut from a spec file (`methods/spec.md`), that file and the slice's checks are part of it.
2. Issue references in the commit messages (`#123`, `Closes #45`), fetched with `gh` when the repo is on GitHub.
3. A path the user gave.
4. A spec file that matches the branch or the feature, under `docs/`, `specs/`, or the project's document folder.

When nothing turns up, skip the spec axis and say in the report that no spec was found.

## 3. 규칙을 찾는다

Search the repo for every file that says how code should be written. `CODING_STANDARDS.md`, `CONTRIBUTING.md`, and the repo's instruction files for agents are on the list whenever they exist.

On top of what the repo documents, the standards axis always carries the smell baseline below. It applies even when the repo documents nothing. Two rules bind it.

- The repo overrides. A documented standard always wins. Where it endorses something the baseline would flag, drop the smell.
- A smell is always a judgment call: a labeled heuristic ("possible Feature Envy"), never a hard violation.

On both, skip anything tooling already enforces.

### 냄새 기준

Each line says what the smell is, then how to fix it.

- **Mysterious Name.** A function, variable, or type whose name does not reveal what it does or holds. Rename it. If no honest name comes, the design is murky.
- **Duplicated Code.** The same logic shape in more than one hunk or file. Extract the shape and call it from both.
- **Feature Envy.** A method that reaches into another object's data more than its own. Move it onto the data it envies.
- **Data Clumps.** The same few fields or parameters keep travelling together. Bundle them into one type and pass that.
- **Primitive Obsession.** A primitive or a string standing in for a domain concept. Give the concept its own small type.
- **Repeated Switches.** The same `switch` or `if` cascade on the same type recurs. Replace it with polymorphism, or with one map both sites share.
- **Shotgun Surgery.** One logical change forces scattered edits across many files. Gather what changes together into one module.
- **Divergent Change.** One file or module is edited for several unrelated reasons. Split it so each module changes for one reason.
- **Speculative Generality.** Abstraction, parameters, or hooks for needs the spec does not have. Delete them, and inline until a real need shows.
- **Message Chains.** Long `a.b().c().d()` navigation the caller should not depend on. Hide the walk behind one method on the first object.
- **Middle Man.** A class or function that mostly delegates onward. Cut it and call the real target.
- **Refused Bequest.** A subclass or implementer that ignores or overrides most of what it inherits. Drop the inheritance and compose.

## 4. 두 축을 따로 읽는다

For a small diff, read both axes yourself, one after the other, and keep the findings apart.

For a larger one, start two delegates together in the 설계 slot, each with a fresh context, so the axes do not color each other.

The standards delegate gets the diff command, the commit list, the list of standards files from step 3, a pointer to the `냄새 기준` section of `methods/code-review.md` (that section only), and this brief:

> Report, per file or hunk where relevant, (a) every place the diff breaks a documented standard, citing the file and the rule, and (b) any baseline smell you spot, naming it and quoting the hunk. Separate hard violations from judgment calls. A breach of a documented standard can be hard. A baseline smell is always a judgment call, and a documented repo standard overrides the baseline. Skip anything tooling enforces. Under 400 words.

The spec delegate gets the diff command, the commit list, the spec (its path, or the lines themselves), and this brief:

> Report (a) requirements the spec asked for that are missing or partial, (b) behavior in the diff that was not asked for, and (c) requirements that look implemented but where the implementation looks wrong. Quote the spec line for each finding. Under 400 words.

When both readings are done, make one more pass that is not an axis. List every function, method, or type whose signature, return value, or meaning the diff changes. Search the repo for each name and open the callers the diff does not touch. A caller the change broke goes with the spec findings, even when no test covers it. The change broke it, so it is this change's defect wherever the file sits. It is not an old problem, and a request to fix what the review finds covers it. When the builder supplied evidence coordinates, batch-read them first and still inspect at least one path outside them so the trail does not hide unvisited callers.

On diffs that touch wiring, security boundaries, or UI integration, also inspect for holes unit suites routinely miss: ignored parameters or stub fields reported as real, new entry paths into a gate that omit arguments or taint/permission checks existing paths pass, fail-open fallbacks or check-to-use gaps, hardcoded mock data or fixed clocks wired into production UI, and UI tests that grep source text instead of asserting rendered state. On a re-review after fixes, focus on each prior finding, the fix diff, and its regression surface rather than re-reading unchanged files from scratch.

## 5. 모아서 돌려준다

Give the two readings one after the other, as they came or lightly cleaned. Do not merge or rerank the findings across the axes. Open with one line: the count per axis and the worst finding within each. A condition is a finding: "fine, as long as X holds" becomes an item that is checked, fixed, or named in the report. Do not pick a single winner across the axes. That is the reranking the separation exists to prevent.

```text
규칙 쪽에서 셋, 명세 쪽에서 둘을 찾았습니다. 고치지는 않았습니다.
규칙 쪽에서 가장 큰 건 `api/orders.ts`입니다. `CONTRIBUTING.md`의 "핸들러에서 DB를 직접 부르지 않는다"를 어겼습니다. 나머지 둘은 판단이 갈리는 냄새입니다. `OrderForm`에 같은 검증이 두 번 나오고, `price`와 `currency`가 늘 붙어 다니는데 타입으로 묶여 있지 않습니다.
명세 쪽에서 가장 큰 건 환불 알림입니다. 할 일 ②의 "환불되면 메일을 보낸다"가 구현되지 않았습니다. 요청에 없던 관리자 화면 필터도 들어가 있습니다.
```
