---
name: 잘못된 상태를 타입으로 막는다
when: Designing a type or a function signature in a statically typed language. Make illegal states unrepresentable, give values that share a primitive but differ in meaning their own types, and derive types from the schema that owns the shape.
group: 구조
---

# 잘못된 상태를 타입으로 막는다

Make the compiler reject impossible states, mismatched primitives, and unhandled variants.

- Brand semantic primitives. When two arguments share a primitive type but mean different things, give each its own type. Validate once, at creation.
- External data is untyped until parsed. JSON, RPC payloads, CLI arguments, config, environment variables, and database rows go through a parse function at the boundary that returns the typed model. See `principles/boundary-discipline.md`.
- Derive types from authoritative schemas. When a schema file owns a shape, derive the type from it. Do not hand-write a parallel one.
- Exhaust variants. Handle every case explicitly, so a new variant fails to compile until it is handled.

```text
`userId`와 `orderId`에 타입을 따로 줬습니다. 둘 다 문자열이라 순서를 바꿔 넘겨도 컴파일이 됐는데, 이제는 컴파일에서 걸립니다.
```
