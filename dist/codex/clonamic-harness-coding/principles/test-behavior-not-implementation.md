---
name: 구현이 아니라 동작을 테스트한다
when: Writing, changing, or deciding whether to keep a test. Assert what users of the code can observe, so the test fails when that behavior breaks and still passes when only the internals change.
group: 검증
---

# 구현이 아니라 동작을 테스트한다

A test is a claim about what users of the code can observe through its interface: return values, errors, state they can read back, and effects on outside systems. Private helpers, internal call order, and intermediate data are implementation.

Judge each test against two imagined edits:

- Break the behavior: a wrong value, a skipped or doubled effect. If the test still passes, it proves nothing. The usual causes are a loose assertion, an expected value computed by the code under test, and an assertion on data the test built itself.
- Change the internals and keep every observable result. If the test fails, it is pinned to the implementation.

Keep a test that catches the first edit and survives the second. Rewrite or delete the rest.

- Drive the code through its public interface with a concrete input, and derive the expected value from the requirement.
- What an external service receives is behavior. A call to an internal helper is not.
- Pair "this never happens" with a case where it does happen.
- Assert the error type callers branch on, not the message.

```text
`calculateTotal` 테스트 셋 가운데 둘을 다시 썼습니다. 내부 함수가 몇 번 불렸는지만 봐서, 합계를 틀리게 바꿔도 통과하던 테스트입니다. 이제는 입력과 기대 합계를 직접 적습니다.
```
