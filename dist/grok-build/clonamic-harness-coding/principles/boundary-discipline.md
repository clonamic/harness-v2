---
name: 경계에서 검사하고 안은 믿는다
when: Placing validation, error handling, or a framework adapter. Guard where data enters the system, trust the types inside, and keep business logic in pure functions.
group: 구조
---

# 경계에서 검사하고 안은 믿는다

Validate, narrow types, and handle errors where data crosses a system boundary: CLI arguments, config files, external APIs, the network.

- Parse raw data into domain types at the boundary. Keep transport and framework types out of the public surface.
- Inside, trust the types. No re-validation, no redundant nil checks.
- Business logic lives in pure functions with no framework dependency. The shell that calls them is thin.

Two tests:

- Is this data crossing a boundary right now? If not, the validation is redundant.
- Can this be a pure function the shell just calls? If yes, extract it.

```text
금액 검사는 요청을 받는 핸들러 한 곳으로 모았습니다. 안쪽 함수 셋에 있던 같은 검사는 지웠습니다. 거기까지 오는 값은 이미 `Amount` 타입입니다.
```
