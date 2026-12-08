---
name: 자료 구조를 먼저 정한다
when: Before writing logic for something new. Settle the core types and data structures first, and decide what goes in as scaffold before any feature.
group: 핵심
---

# 자료 구조를 먼저 정한다

Get the data shape right before you write logic. With the right structures, the code after them is obvious.

- Define the core types early. Trace every access pattern and choose structures that fit the dominant paths. DRY the structure, not every line.
- Before two actors share state, ask what happens if the other one changes it at the same time. If the answer is not "nothing", isolate it. See `principles/separate-before-serializing-shared-state.md`.
- Scaffold first. Whatever helps every later phase (CI, tests, shared types) goes in first, after dead code is removed. When you commit, keep each commit small and single-purpose.

```text
코드를 쓰기 전에 주문 상태의 타입부터 정했습니다. 화면 셋이 모두 상태별로 묶어서 읽길래, 목록이 아니라 상태를 키로 하는 맵으로 잡았습니다.
```
