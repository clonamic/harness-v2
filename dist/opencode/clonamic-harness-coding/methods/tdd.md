---
name: 테스트 먼저
when: The user asked for TDD, a failing test, or a regression test, or the change has an obvious test target the suite can already run. Skip it when the test path is unclear or the test would need infrastructure the suite does not have.
---

# 테스트 먼저

TDD is the red → green loop: make the behavior executable as a failing test, then write only enough code to pass it. For a bug, that is a focused regression test that fails before the fix and passes after it. Every section below applies on every cycle.

## 쓸 때와 쓰지 않을 때

Do not force a test. The bar is what the test costs, not how many modules it crosses. A test that runs several real modules through one public interface is the good kind, and it is usually cheap. Skip the new test when it would need infrastructure the suite does not have (a service to start, a database to seed, a browser to drive), broad harness setup, brittle mocks, production-only state, vague reproduction steps, or large unrelated fixture churn. Use the closest executable check instead: a targeted script, a reproduction command, browser automation, a snapshot comparison, or a log assertion.

Prefer no new test over a bad one. A bad test mostly tests mocks, encodes current implementation details, depends on timing or unrelated global state, needs expensive infrastructure for a small fix, or would be deleted right after it proved the fix.

## 좋은 테스트

A test verifies behavior through a public interface, per `principles/test-behavior-not-implementation.md`. It reads like a specification: "user can check out with a valid cart" names a capability, and it survives a refactor because it does not care about internal structure. Name tests in the terms of the project's glossary and respect its decision records, per `methods/domain-modeling.md`.

Examples are in `methods/tdd/tests.md`. When to mock is in `methods/tdd/mocking.md`.

## 이음매: 테스트를 두는 곳

A seam is the public boundary where you observe behavior without reaching inside. Tests live at seams, never against internals.

You cannot test everything. Before the first test, write down the seams you will test, each with one line on what it catches and what it misses. That is how the effort lands on critical paths and complex logic instead of every edge case. The choice is yours to make: log it and put it in the report. Write no test at a seam you did not name.

When the shape of the interface is itself in question (how deep the module is, where the seam belongs, what to expose), take the terms from `methods/codebase-design.md`.

## 피할 것

- **Implementation-coupled.** It mocks internal collaborators, tests private methods, or verifies through a side channel such as querying the database instead of using the interface. The tell: the test breaks on a refactor that changed no behavior.
- **Tautological.** The assertion recomputes the expected value the way the code does, so it passes by construction and can never disagree with the code. An expected value comes from an independent source of truth: a known-good literal, a worked example, the spec.
- **Horizontal slicing.** All the tests first, then all the implementation. Bulk tests verify imagined behavior. They test the shape of things, go insensitive to real changes, and commit you to a test structure before you understand the implementation. Work in vertical slices: one test, one implementation, repeat. Each test is a tracer bullet that responds to what the last cycle taught you.

## 루프

1. Understand the behavior: what is intended, what happens now, the affected path, and the smallest observable case.
2. Choose the narrowest executable check that still enters through a public interface. Prefer the closest test the codepath already has, whatever its level. If no practical test path is obvious, do not build one from scratch to satisfy the loop.
3. Write the failing test first: the smallest one that encodes the intended behavior. It must not mirror the current implementation.
4. Run it before you touch production code, and confirm it fails for the intended reason. If it passes, or fails for an unrelated reason, fix the test first.
5. Make the smallest production change that passes it while nearby contracts hold. Do not anticipate future tests or add speculative features.
6. Run it again and confirm it passes.

One slice per cycle: one seam, one test, one minimal implementation. Refactoring is not part of the loop. Leave it, and name in the report what you would reshape.

## 지킬 것

- Do not change a test merely to match a wrong implementation.
- Do not weaken an existing assertion unless the expected behavior truly changed and the reason is clear.
- Keep a regression test on the bug, at a seam that replays the bug as it happened (`methods/diagnosing-bugs.md`, section 4). No broad fixture churn and no unrelated coverage.
- For a flaky bug, make the test deterministic where you can, and write down the signal it locks.
- When the bug exposes a wider class of failures, land the focused regression first. Then consider sibling coverage.

## 보고

Report the evidence, not only the outcome: the test or check that failed first and the failure it produced, the run that passes now, and any nearby validation. If you could not show a failure first, say why and name the closest check you used instead.

```text
빈 장바구니로 결제하면 500이 나던 것을 고쳤습니다.
먼저 `test_checkout_rejects_empty_cart`를 썼고, 고치기 전에는 400이 아니라 500이 와서 실패했습니다. 지금은 통과하고, 결제 테스트 31개도 모두 통과합니다.
테스트는 결제 API 한 곳에만 뒀습니다. 장바구니 안쪽 함수는 따로 테스트하지 않았습니다.
```
