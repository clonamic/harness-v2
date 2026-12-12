---
name: 전문 용어로 다시 쓰기
when: The user asks what the thing they are building is called, or wants their description rewritten in expert terms. Teach the terms, borrow from neighboring fields that solved it under other names, and rewrite the description.
---

# 전문 용어로 다시 쓰기

Teach the user the expert words for what they are building. Start from their own files, code, and description, not from a summary.

When the description could name more than one problem, first list the two or three it could be. Give each the one term that names it and the sign that tells it apart from the others. Then teach the words for the most likely one and say why you picked it.

1. **Terms.** Give 8 to 12, ranked by how much each would change what gets built. For each: the word in its original spelling, its meaning in one plain sentence, the part of their description it names, one real project, paper, or system that uses it that way, with a link, and what it lets them ask an agent for.
2. **Neighboring fields.** Pick two or three that solved the same shape of problem under other names. For each: what carries over, where the analogy breaks, and which terms come back.
3. **What is missing.** Name what they did not mention and should care about.
4. **Rewrite.** Rewrite their description with the new words.

Open every link and confirm the source uses the term that way. Cut any citation you cannot confirm. When the session cannot open links, give none and say so. No padding.

```text
멱등성(idempotency)은 같은 요청을 여러 번 보내도 결과가 한 번 보낸 것과 같은 성질입니다. 하신 설명에서 "재시도해도 결제가 두 번 되면 안 된다"가 이겁니다. HTTP 표준이 PUT과 DELETE를 이렇게 정의합니다(https://www.rfc-editor.org/rfc/rfc9110#section-9.2.2). 이 말을 알면 "결제 요청을 멱등하게 만들어 줘"라고 시킬 수 있습니다.
```
