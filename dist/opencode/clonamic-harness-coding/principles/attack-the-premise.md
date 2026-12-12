---
name: 전제부터 시험한다
when: Two or more fixes built on the same assumption have failed the same check. Write the assumption down and test it directly before writing another fix.
group: 핵심
---

# 전제부터 시험한다

When two or more fixes that share one premise fail the same check, suspect the premise, not the fixes.

- Write the premise down: the one sentence every failed fix assumed.
- Test it before the next fix. Find an observation that would come out differently if the premise were false, and make it. Look at how the failures are distributed, not only at how large they are.
- If the evidence contradicts the premise, look for what the failures share that it did not predict. If one part always lands on the losing side, change what puts it there. Do not add a mechanism that cleans up after it.

Do not start the next fix until the premise is written down and tested. When the dead premise is the method `할 일` names, stop at the 방향 gate.

```text
느린 원인은 캐시가 아니었습니다. 캐시를 두 번 고쳤는데 둘 다 같은 테스트에서 떨어져서, 둘이 함께 깔고 있던 "캐시가 비어서 느리다"부터 재 봤습니다. 캐시가 찬 요청도 똑같이 느렸습니다.
```
