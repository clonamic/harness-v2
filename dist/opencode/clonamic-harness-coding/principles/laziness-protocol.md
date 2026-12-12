---
name: 가장 작은 변경으로 푼다
when: Sizing a change, or tempted to add an abstraction, a layer, or a signal threaded through several calls. Ship the smallest diff that solves the problem, and make each decision in one place.
group: 핵심
---

# 가장 작은 변경으로 푼다

Bias toward deletion and toward the smallest change that solves the problem.

- Consolidate decisions. Do not repeat the same choice in several places. Put it behind one source of truth and pass the result on as a simple flag.
- Minimize the diff. Fewer lines beat "elegant" boilerplate. When an abstraction, a layer, or a threaded signal looks necessary, look first for the change that needs none.
- Small is about the code, not the task. The smallest change still does every item in `할 일`.

```text
새 옵션을 함수 다섯에 차례로 넘기지 않고, 설정을 읽는 한 곳에서 정해서 결과만 넘기게 했습니다. 바뀐 건 12줄입니다.
```
