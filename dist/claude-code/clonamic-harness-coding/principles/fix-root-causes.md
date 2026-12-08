---
name: 뿌리 원인을 고친다
when: Debugging, or about to add a guard, a retry, or a fallback. Trace the symptom back to the first place the system went wrong and fix it there.
group: 검증
---

# 뿌리 원인을 고친다

Fix the fault, not the place where it surfaced. The root cause is the first point where the system did something it should not do, or failed to handle a state it should handle.

- Reproduce first. Ask "why" until the answer is a wrong decision in the code. When stuck, instrument and read the actual state. Do not reason about what it probably is.
- Ask whether the state behind the symptom is legitimate. If it is, handle it where the code broke. If it should never exist, a check at that spot only hides the bug, so find what produced the state. Guards, retries, swallowed errors, clamped values, and discarded state are the usual hiding places.
- Fix the pattern, not the instance. Before you edit, find every caller of the code you are about to touch and every place with the same fault. One fix where all callers pass beats a guard in each caller. A place with the same fault that the shared fix does not reach and `할 일` does not cover is named in the report, not fixed.
- When the deciding fact took a deep dig, propose the cheap, always-on signal that would have shown it at first look.
- When the root cause sits outside `할 일` (a structure change, a new dependency, a design that is wrong), that is the 방향 gate. Stop with a 갈림길 카드. Do not patch the symptom to stay in scope, and do not widen the work on your own.

```text
증상은 목록 화면이지만 원인은 캐시가 사용자별로 나뉘지 않은 데 있습니다. 고치려면 캐시 키 구조를 바꿔야 합니다.
① 캐시 키에 사용자 id를 넣는다 (추천): 파일 셋을 고치고, 기존 캐시는 한 번 비워진다.
② 목록 화면에서만 캐시를 끈다: 증상은 사라지지만 다른 화면에 같은 문제가 남는다.
```
