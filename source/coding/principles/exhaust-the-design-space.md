---
name: 설계안을 여럿 만들어 견준다
when: A new interaction or an architectural decision with no precedent in the codebase, or a product choice that depends on feel. Build two or three competing prototypes and compare them side by side before committing.
group: 핵심
---

# 설계안을 여럿 만들어 견준다

With no precedent to follow, the first design that comes to mind is a sample of one. Build two or three competing prototypes and compare them side by side before you commit. Where the codebase already has a precedent, follow it.

This covers architecture and new interactions. It also covers product design decisions where the experience depends on feel, not logic.

Keep the variants cheap and throwaway, per `playbooks/prototype.md`. When an implementation admits several valid shapes, run them against each other per `methods/arena.md`.

```text
순서 바꾸기를 세 가지로 만들어 견줘 봤고, 손잡이를 잡아 끄는 방식을 추천합니다. 줄 전체를 끄는 방식은 휴대폰에서 스크롤과 부딪혔고, 길게 누르는 방식은 반응이 늦게 느껴졌습니다. 셋 다 `scratch/reorder/`에서 눌러 볼 수 있습니다.
```
