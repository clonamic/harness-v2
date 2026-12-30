# 용어집 서식

## 모양

```md
# {맥락 이름}

{이 맥락이 무엇이고 왜 있는지 한두 문장.}

## 용어

**주문** (`Order`):
고객이 상품을 사겠다고 낸 요청.
_쓰지 않는 말_: 구매, 거래

**청구서** (`Invoice`):
배송이 끝난 뒤 **고객**에게 보내는, **주문**의 대금 요청.
_쓰지 않는 말_: 계산서, 결제 요청

**고객** (`Customer`):
**주문**을 내는 사람이나 조직.
_쓰지 않는 말_: 클라이언트, 구매자, 계정
```

## 규칙

- **Be opinionated.** When several words exist for one concept, pick the best one and list the others under `_쓰지 않는 말_`.
- **Keep definitions tight.** One or two sentences. Define what the thing is, not what it does.
- **Bold other glossary terms inside a definition**, and let the sentence around them say how the two relate.
- **Give the code name** in backticks beside the term when the code spells it differently from the word people say.
- **Include only terms specific to this project's context.** General programming concepts (timeouts, error types, utility patterns) do not belong, however much the project uses them.
- **Group terms under subheadings** when natural clusters emerge. A flat list is fine for one cohesive area.

## 맥락이 여럿일 때

Most projects have one context: one `용어집.md` in the document folder. When the same word means different things in different parts of the system, the project has several. Then each context keeps its own glossary, and a `용어집-지도.md` in the document folder lists the contexts, where each glossary lives, and how the contexts relate.

```md
# 용어집 지도

## 맥락

- [주문](./주문/용어집.md): 고객의 주문을 받고 추적한다
- [청구](./청구/용어집.md): 청구서를 만들고 결제를 처리한다
- [배송](./배송/용어집.md): 창고에서 물건을 꺼내 보낸다

## 관계

- **주문 → 배송**: 주문이 `OrderPlaced` 이벤트를 내고, 배송이 받아서 출고를 시작한다
- **배송 → 청구**: 배송이 `ShipmentDispatched` 이벤트를 내고, 청구가 받아서 청구서를 만든다
- **주문 ↔ 청구**: `CustomerId`와 `Money` 타입을 함께 쓴다
```

Infer the structure:

- A map exists: read it to find the contexts.
- Only one glossary exists: one context.
- Neither exists: create `용어집.md` when the first term is resolved.

With several contexts, infer which one the topic belongs to. Ask when it is unclear. A context keeps its own decisions in a `결정-기록.md` beside its glossary. System-wide decisions stay in the document folder.
