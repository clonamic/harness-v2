---
name: 부르는 곳을 옮기고 옛 API를 지운다
when: Introducing a new internal API while callers of the old one still exist. Move every caller and delete the old API in the same wave, with no compatibility layer.
group: 구조
---

# 부르는 곳을 옮기고 옛 API를 지운다

When a new internal API replaces an old one, migrate every caller and delete the old API in the same wave. Keep no compatibility layer, no shim, and no old and new paths side by side.

Update the tests to assert the new contract. Delete tests that only protect implementation details from before the refactor.

This applies when all three hold:

- no external user depends on backward compatibility;
- the project can absorb a coordinated breaking change;
- the new API is part of a simplification or a refactor.

If a caller outside the project turns up, the wave cannot finish as planned. Stop at the 방향 gate.

```text
`fetchUser`를 부르던 14곳을 모두 `loadUser`로 옮기고 옛 함수는 지웠습니다. 호환용 래퍼는 남기지 않았습니다. 옛 함수의 내부 호출 순서만 보던 테스트 둘은 지웠고, 나머지는 새 계약을 보게 고쳤습니다.
```
