# 깊게 캐묻기

The user asked to be grilled in so many words. That changes two things in `SKILL.md`: which decisions reach the user, and when you stop. Everything else in its sections 1 to 5 holds, the 의도 줄 above the first round included. Deep mode lasts until this grill closes.

- Walk the whole tree. Nothing is defaulted silently: a decision that is the user's to make is asked even when it is cheap to change.
- Facts are still yours to find. Never ask the user for what you could look up. What a run would show is still yours to try, and what the user already stated is settled.
- Ask the whole frontier in one numbered round. The cap of about five does not apply here.
- Every question still carries your recommended answer, worded so "승인" accepts it. For a decision that is cheap to change, say that in place of the cost.
- Each answer moves the frontier outward. Ask the next round, and go on until no branch is left. That is the stopping rule here. The question in section 3, step 1 of `SKILL.md` is not.
- "그만" still closes at once. The close then lists what you decided for the branches not yet asked.

Open each round by saying where the user is:

```text
캐물어 달라고 하셔서 나중에 바꾸기 쉬운 것까지 모두 묻겠습니다. 지금 답하실 수 있는 것은 여섯입니다.
추천대로면 "승인"이라고만 해 주세요. 다르게 하고 싶은 게 있으면 그 번호만 답해 주세요.
```

```text
주신 답에 달린 가지가 셋 더 있습니다. 이번에도 추천대로면 "승인"이라고만 해 주세요.
```

Close with the whole list of what was settled, one line for each decision. Unlike the close in section 4 of `SKILL.md`, this one waits for a last "승인", because the list is long:

```text
가지를 모두 돌았습니다. 더 정할 것은 남지 않았습니다. 정한 것은 아래와 같습니다.
- 혼자 쓰는 도구로 만들고 파일에 저장한다.
- 받아쓴 글만 받는다.
- 항목마다 원문 문장을 붙인다.
- 결과는 마크다운 파일 하나로 낸다.

할 일: ① 받아쓴 회의록에서 결정과 할 일을 뽑는 명령을 만든다 ② 항목마다 원문 문장을 붙인다 ③ 결과를 마크다운 파일로 낸다
하지 않을 일: 녹음 받아쓰기, 로그인과 공유
맞으면 "승인"이라고만 해 주세요. 틀린 줄이 있으면 그 줄만 고쳐 주세요.
```
