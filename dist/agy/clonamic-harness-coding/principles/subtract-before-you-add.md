---
name: 더하기 전에 뺀다
when: Deciding the order of an addition, a refactor, or a rewrite. Remove dead code, redundant checks, and stubs first, then build on the simpler base.
group: 핵심
---

# 더하기 전에 뺀다

When a system has to change, remove complexity first and build second. Default to subtraction. Leave the design a little simpler and more capable than you found it, behind the same or a smaller surface.

- Sequence removal before construction.
- Cut before you polish. Get to the minimum, then invest in quality.
- Design for the usage you observe, not for edge cases you imagine.
- Add no validator, parser, or guard the spec does not demand.
- Simplify prompts too. Drop redundant instructions and heavy templates.
- A reference with nothing new in it gets deleted, not left as a stub.

Subtract inside the code `할 일` covers. Dead weight you notice outside it stays where it is, with one line in the report.

```text
새 어댑터를 붙이기 전에 아무도 부르지 않는 옛 어댑터 둘을 먼저 지웠습니다. 남은 하나에 맞춰 짜니 새 코드는 40줄로 끝났습니다.
결제 쪽에도 안 쓰는 검증 함수가 보입니다. 이번 범위가 아니라서 손대지 않았습니다.
```
