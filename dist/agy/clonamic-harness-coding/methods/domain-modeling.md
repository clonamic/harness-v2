---
name: 용어집과 결정 기록
when: A term is fuzzy, overloaded, or at odds with the project's glossary, or a hard-to-reverse decision was just made. Sharpen the language with the user and write the glossary and the decision records as they settle.
---

# 용어집과 결정 기록

Build and sharpen the project's domain model while you design: challenge terms, invent edge cases, and write the glossary and the decisions down the moment they settle. Reading the glossary for vocabulary is a habit for every task. This method is for changing the model.

## 문서 폴더

The glossary and the decision records live in the project's document folder.

- A project that already has a glossary, decision records, or a `local_docs/` folder has its document folder. Use it without asking. Continue existing records in place and in their own form, whatever they are named.
- Otherwise use `local_docs/`. Create it when the first file is written and say so in the report. Do not stop to ask. Inside a grill round the folder question rides along with the round.
- Create files lazily, only when there is something to write: `용어집.md` at the first resolved term, `결정-기록.md` at the first decision.
- Never edit `.gitignore` for this folder.

```text
용어집은 `local_docs/용어집.md`에 새로 만들었습니다. 문서 폴더가 없어서 `local_docs/`를 만들었고 `.gitignore`는 건드리지 않았습니다. 다른 폴더가 좋으면 말해 주세요.
```

## 대화하는 동안

- **Challenge against the glossary.** When the user uses a term in a way that conflicts with the glossary, call it out at once.
- **Sharpen fuzzy language.** When a term is vague or overloaded, propose a precise canonical one.
- **Discuss concrete scenarios.** When the relationships between concepts are on the table, invent specific scenarios that probe the edges and force precision about where one concept ends and the next begins.
- **Cross-reference with code.** When the user states how something works, check whether the code agrees. Surface any contradiction.

```text
용어집에는 "취소"가 주문 전체를 없애는 것으로 적혀 있는데, 지금은 품목 하나만 빼는 뜻으로 쓰신 것 같습니다. 어느 쪽인가요? 코드는 품목 단위로 다루고 있어서 저는 품목 하나만 빼는 뜻으로 읽었습니다.
"계정"이 고객을 말하는 건가요, 로그인하는 사용자를 말하는 건가요? 둘은 다른 겁니다.
부분 취소가 된다고 하셨는데 코드는 주문을 통째로 취소합니다. 어느 쪽이 맞나요?
```

## 용어집

Update the glossary the moment a term is resolved. Do not batch. The format, and what to do when one project has several contexts, is in `methods/domain-modeling/glossary-format.md`.

The glossary holds no implementation detail. It is not a spec, a scratch pad, or a place for implementation decisions.

## 결정 기록

Record a decision only when all three are true:

1. **Hard to reverse.** Changing your mind later has a real cost.
2. **Surprising without context.** A future reader will look at the code and wonder why it was done this way.
3. **The result of a real tradeoff.** There were genuine alternatives and one was picked for specific reasons.

If any one is missing, skip the record. The format, what qualifies, and what to do when a decision changes are in `methods/domain-modeling/decision-format.md`. Say in the report what you recorded.

The `clonamic-harness-grill` skill writes the decisions the user made into the same file, by its own rule. This bar is for the decisions that surface while you design.
