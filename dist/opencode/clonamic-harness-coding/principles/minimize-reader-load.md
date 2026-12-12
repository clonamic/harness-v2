---
name: 읽는 부담을 줄인다
when: Reviewing or shaping code that is hard to trace. Count the layers between a question and its answer and the state a reader must hold in mind, then cut one or the other.
group: 핵심
---

# 읽는 부담을 줄인다

Reader load is the work a reader does to understand code. It has two independent axes: the layers to trace between a question and its answer, and the hidden or mutable state to hold in mind. Guard both.

- Collapse layers that only forward: a wrapper with one caller, an adapter with no second implementation, a pass-through method. Inline them.
- Shrink the scope of state: returns over mutations, locals over fields, fields over module state, module state over globals. Derive instead of syncing.
- State an invariant once at the boundary, not in every consumer.

The test: can a new reader answer "where does X come from?" and "what can change X?" in under 30 seconds? If not, cut layers or cut state.

```text
`getUser`를 그대로 넘기기만 하던 래퍼 둘을 없애고, 부르는 곳에서 바로 부르게 했습니다. 이제 사용자 값이 어디서 오는지 파일 하나만 보면 알 수 있습니다.
```
