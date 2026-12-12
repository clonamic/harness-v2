---
name: 까닭 추적
when: Explaining why code is the way it is, such as design rationale, why an option was picked, what led to a regression, a postmortem, or where a threshold came from. Answer from the record of commits and discussions, not from the code.
---

# 까닭 추적

Answer from the record, not the code. Read the commits and the pull request discussions that introduced the target and each later change. When the trail is thin, read other sources, such as the project's decision records and the issue tracker.

Cite what the authors wrote. Mark your own inferences as inferences. Say what the record does not answer.

```text
재시도를 3번으로 묶은 건 작년 3월 장애 때문입니다. 그때 PR 설명에 "무한 재시도가 결제 서버를 다시 쓰러뜨렸다"고 적혀 있습니다.
왜 하필 3인지는 기록에 없습니다. 당시 타임아웃이 10초였으니 30초 안에 끝내려던 것 같은데, 이건 제 추측입니다.
```
