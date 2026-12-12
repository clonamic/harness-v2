---
name: 처음부터 있던 요구처럼 다시 설계한다
when: A new requirement has to go into a design that was built without it. Redesign as if it had been there from day one instead of bolting it on.
group: 핵심
---

# 처음부터 있던 요구처럼 다시 설계한다

Do not bolt a change onto the existing design. Redesign as if the requirement had been a founding assumption. This is what keeps later options open.

- Read every affected file and understand the current design first.
- Ask: "If we wrote this from scratch with this requirement, what would we build?"
- Carry the change through every reference: types, docs, examples, rationale sections.
- Think through the whole redesign, then deliver it in increments.

A redesign that reaches past `할 일` is a structure change. Stop at the 방향 gate with both designs on the card. Do not bolt it on to stay in scope, and do not rebuild on your own.

```text
내보내기에 PDF를 더하는 길이 둘입니다. 지금 구조는 CSV 하나만 생각하고 짠 거라, 어느 쪽이냐에 따라 고치는 범위가 달라집니다.
① 형식마다 모듈을 두는 구조로 다시 짠다 (추천): 파일 넷을 고친다. 다음 형식은 모듈 하나만 더하면 된다.
② CSV 내보내기 안에 PDF 분기를 넣는다: 오늘은 빠르지만 형식이 늘 때마다 분기가 는다.
```
