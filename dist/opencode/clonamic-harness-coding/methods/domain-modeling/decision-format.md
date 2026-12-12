# 결정 기록 서식

Decisions go in `결정-기록.md` in the document folder, one section each, newest last. Create the file when the first decision needs it. The `clonamic-harness-grill` skill appends to the same file, in the same shape: the decisions the user made, and one section of defaults.

## 모양

```md
## {결정의 짧은 제목}

{한 문장에서 세 문장. 어떤 상황이었고, 무엇을 정했고, 왜 그랬는지.}
```

That is all. A record can be one paragraph. The value is in recording that a decision was made and why, not in filling out sections.

Add these lines only when they earn their place. Most records need neither.

- `고려한 대안`: only when the rejected alternatives are worth remembering.
- `따르는 결과`: only when non-obvious downstream effects need calling out.

## 결정이 바뀔 때

The code says what the system does and stays the source of truth for it. A record adds why. When the code moves on from a record, write a new record for the new decision, list the old approach under `고려한 대안` with why it was dropped, and delete the old record. Delete a record for no other reason. The decisions the user made are not yours to prune.

## 기록할 만한 것

All three must be true: hard to reverse, surprising without context, and the result of a real tradeoff. A decision that is easy to reverse you will simply reverse. One that surprises no one needs no explanation. One with no real alternative records only "we did the obvious thing".

- **Architectural shape.** "We use a monorepo." "The write model is event-sourced, and the read model is projected into Postgres."
- **Integration patterns between contexts.** "Ordering and billing talk through domain events, not synchronous HTTP."
- **Technology choices that carry lock-in.** Database, message bus, auth provider, deployment target. Not every library, only the ones that would take a quarter to swap out.
- **Boundary and scope decisions.** "Customer data is owned by the customer context. Other contexts reference it by id only." An explicit no is worth as much as a yes.
- **Deliberate deviations from the obvious path.** "Manual SQL instead of an ORM, because X." Anything where a reasonable reader would assume the opposite. These stop the next engineer from "fixing" something deliberate.
- **Constraints not visible in the code.** "No AWS, for compliance." "Responses under 200ms, because of the partner API contract."
- **Rejected alternatives, when the rejection is non-obvious.** If you weighed GraphQL and picked REST for subtle reasons, record it, or someone will suggest GraphQL again in six months.
