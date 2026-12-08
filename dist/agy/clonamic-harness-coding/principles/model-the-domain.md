---
name: 도메인을 구조에 담는다
when: Writing stateful logic, or code that branches a lot or repeats one shape assumption across files. Encode the domain in a data structure instead of scattered conditionals.
group: 구조
---

# 도메인을 구조에 담는다

Encode the domain in a data structure. Do not scatter it across conditionals. The right structure makes invalid states unrepresentable and deletes branches.

Reach for:

- a state machine over scattered booleans or phase checks;
- a typed model over loose parameters;
- a map, a registry, or a discriminated union over branching spread across files;
- a reducer over ad hoc mutations;
- an index, a queue, or a normalized collection where the access pattern calls for it.

Do not force it. Keep boring code when the shape is clear, local, and unlikely to grow. Distrust an abstraction that adds indirection without removing branches or invalid states.

The sign you skipped this: a feature grows an if/else chain by one more branch, or a second boolean has to stay in sync with the first.

Reshaping existing code this way when `할 일` does not ask for it is a structure change. Stop at the 방향 gate.

```text
`isLoading`과 `hasError`를 따로 두지 않고 상태 하나(대기, 불러오는 중, 성공, 실패)로 묶었습니다. 둘 다 참인 경우가 아예 생기지 않고, 화면 쪽 분기 넷이 사라졌습니다.
```
