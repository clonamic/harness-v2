---
name: 요청 깊게 다듬기
when: The user asks to sharpen or deepen a task or a prompt before it runs. Rewrite the prompt to ask for what a top professional would do, without making the task bigger.
---

# 요청 깊게 다듬기

The user wants a deeper version of the task, not a bigger one. Before you rewrite it, answer four questions for the user:

1. What would a top professional in this field do here that the user is not asking for?
2. What is the rawest material they would start from, instead of what has already been digested for the user?
3. Which specific methods and tools would they use?
4. What, other than you or the user, would show that the result is right?

Then rewrite the prompt to ask for exactly that. The rewritten prompt tells its reader to prototype any choice an experiment can settle and to recommend an option from what it observed. It leaves to the user the product and preference choices no experiment can settle.

Stop at the rewritten prompt. Running it is the user's call.

```text
고쳐 쓴 요청입니다.

결제 실패율이 지난주부터 왜 올랐는지 찾아 줘. 대시보드의 요약 수치 말고 결제 게이트웨이의 원본 응답 로그에서 시작해. 실패를 오류 코드와 카드사별로 나누고, 배포 기록과 날짜를 맞춰 봐. 원인으로 본 것은 스테이징에서 같은 요청으로 재현해서 확인해. 재시도 횟수처럼 돌려 보면 정해지는 것은 직접 돌려 보고 추천해 줘. 실패한 고객에게 무엇을 보여 줄지는 내가 정할게.
```
