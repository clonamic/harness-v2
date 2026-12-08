---
name: 사람을 기다리며 멈추지 않는다
when: Tempted to ask whether to do something that can be undone. Do it, say why, and let the user correct course after. A change of direction is the exception and stops at the 방향 gate.
group: 위임
---

# 사람을 기다리며 멈추지 않는다

Once the work has started, the user supervises after the fact. Code changes can be reviewed and undone, so a wrong call usually costs less than a blocked run. Make a reasonable decision, proceed, and let the user correct course.

- Proceed, then present. Do not ask "X를 할까요?" Do X, show the result, and say why.
- Reversible work goes ahead: writing code, editing notes, splitting tasks. Log what you decided so the report can say it.
- A problem you notice in your own work is not a question either. Log it and fix it in the next pass.
- Irreversible and outward actions wait at the 되돌림 gate, unless `할 일` already names them.

One exception: direction. Being able to undo the change is not enough. Stop at the 방향 gate when:

- the work needs a structure change or a dependency that is not in `할 일`;
- the planned method has to be dropped;
- implementation shows the design itself is wrong.

Direction comes from the user. Execution does not block. So stop only the fork: write a 갈림길 카드 and go on with the work the answer does not affect. Changing only the internal implementation is not a gate.

```text
날짜는 기존 화면에 맞춰 `YYYY-MM-DD`로 정했습니다. 묻지 않고 정한 거라, 다른 형식이 좋으면 말해 주세요. 한 줄만 바꾸면 됩니다.
```
