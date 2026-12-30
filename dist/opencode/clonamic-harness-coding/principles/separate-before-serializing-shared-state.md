---
name: 공유 상태는 줄 세우기 전에 나눈다
when: Concurrent actors might write the same file, branch, key, or object. Give each its own target first, and add a lock or an order only when one shared writer is a real invariant.
group: 구조
---

# 공유 상태는 줄 세우기 전에 나눈다

When concurrent actors might write the same file, branch, key, or object, first ask whether they need one shared object or are publishing independent facts.

- Default to separation. Give each actor its own file, key, branch, or state directory, and merge only where the state is read.
- Two workers writing their own field into one `state.json` is still shared mutation.
- Serialize only when one shared write target is a real invariant. Then do it structurally: a lockfile, a single writer, sequential phases, compare-and-swap.
- Instructions are not concurrency control. "We need a lock" is a smell to check first.

```text
하위 에이전트 셋이 결과를 한 파일에 쓰지 않고 저마다 `results/<이름>.json`에 쓰게 했습니다. 합치는 건 다 끝난 뒤 읽을 때 한 번만 합니다. 잠금은 만들지 않았습니다.
```
