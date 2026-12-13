---
name: clonamic-harness-grill
description: Settle, before building starts, the few decisions that only the user can make and that are costly to reverse. Look up facts, try what a run can show, default what can be undone, ask the rest in numbered rounds with a recommended answer each, and close with one list of the defaults. Use when the request is to build something new (a product, a feature, a new command or tool) and leaves its behavior or structure open, and when the user asks to have a plan or an idea questioned. Not for a small fix or a bug fix. 호출 낱말 - 캐묻기, 캐물어 줘, 인터뷰, 뭘 만들지, 요구사항 정리, 설계 질문, 결정 기록.
---

# 캐묻기

Everything the user reads is Korean, in 존댓말 even when the user writes in 반말. Copy the Korean formats below as written. When the always-on rules set another language or tone from the user's settings, follow that instead and translate the formats.

Reach a shared understanding in as few questions as it takes. Ask only what would force a rework if you guessed wrong. Decide the rest yourself and show it once.

One exception. When the request asks to be grilled in so many words ("캐물어 줘", "꼬치꼬치 물어봐", "grill me"), read `deep.md` in this skill's folder before you sort or ask anything, and follow it. It replaces which decisions reach the user (section 2) and when you stop (sections 3 and 4). A vague request does not count, and neither does a request to look a plan over.

## 1. 언제 시작하는가

| Start on your own | Do not start |
|---|---|
| What to build is unclear: a new product, a large feature | A small fix or a bug fix |
| What to build is settled but its structure is not | The request already settles the method |
| The user asks to have a plan or an idea questioned | The user said "바로 해" or "끝까지 해" |

- When you do not start, each open point becomes a default in `가정`.
- One phrase that reads two ways is the 해석 gate. Use a 갈림길 카드, not a grill.
- 의도 줄 still come first. Fill them as far as the request goes, and put the first round where the confirmation line would go.

## 2. 무엇을 묻는가

Map the open decisions as a tree: each decision branches into the ones that hang off it. Sort every decision before you ask anything.

| The decision is | Do |
|---|---|
| Already stated by the user | Take it as settled. Do not ask it back, and let no later decision break it: a command line, a file shape, or a name the user spelled out works exactly as written when you finish. A later decision may add to it only as an option that can be left out |
| A fact about the project, a tool, or the world | Find it yourself. Never ask the user for what you could look up |
| Something a run would show | Try it with the smallest throwaway that answers it, outside the project's source |
| Cheap to change later | Take your recommended value and log it |
| The user's alone to answer, and costly to reverse if wrong | Ask |

Only the last row reaches the user, and both of its conditions must hold. Decisions that often land there: the goal and who uses it, what it will not do, the shape of the data, the module boundaries, what happens on failure, what counts as done. These are examples, not a checklist. Ask one only when it is still open.

## 3. 질문 라운드

1. Before every round, the first included, ask yourself: "지금 만들기 시작하면 나중에 뒤엎어야 할 결정이 남아 있는가?" If not, go to section 4.
2. Finish the lookups and trials first, so no question rests on a fact you could have found.
3. A round is the frontier: every decision to ask whose prerequisites are settled. Ask all of them at once, numbered. A question whose answer depends on another one still open waits for a later round.
4. Each question says what it decides and what changing it later would cost, then gives your recommended answer. Word it so "승인" accepts the recommendation.
5. Under the questions, show the defaults you have taken so far, as the list in section 4 describes it, so the same answer can correct them. One wait covers both.
6. Wait for the answer. "승인" or any other clear yes takes every recommendation. An answer to some numbers takes the recommendation for the rest. So does "몰라" or "알아서 해". Never ask a settled question again.
7. Redraw the tree. Answers settle branches and can open new ones. Sort the new ones as in section 2. A default you showed and the user left alone stands: they read it and let it stand. If the answers lead you to change one, do not build on the changed line. Show the old line and the new one, say which answer moved it, and wait once more.

Use the question-card tool when the environment has one, with the recommended option first. Otherwise write plain text:

```text
만들기 전에 정해야 할 게 셋 있습니다. 나중에 바꾸려면 다시 만들어야 하는 것만 골랐습니다.
추천대로면 "승인"이라고만 해 주세요. 다르게 하고 싶은 게 있으면 그 번호만 답해 주세요.

1. 누가 쓰는 도구인가요? 혼자 쓰는지 팀이 함께 쓰는지에 따라 저장 방식과 로그인이 통째로 달라집니다.
   추천은 혼자 쓰는 쪽입니다. 파일에 저장하고 로그인은 만들지 않습니다.

2. 회의록은 어떤 모양으로 들어오나요? 녹음까지 받으면 받아쓰기가 붙어서 만드는 양이 두 배쯤 됩니다.
   추천은 이미 받아쓴 글만 받는 쪽입니다.

3. 뽑아낸 할 일이 틀렸을 때 무엇으로 확인하게 할까요? 근거 문장을 함께 저장할지에 따라 데이터 모양이 달라집니다.
   추천은 항목마다 원문 문장을 붙이는 쪽입니다.

묻지 않고 정한 것도 아래에 적었습니다. 틀린 줄이 있으면 그 줄만 고쳐 주세요.
- 회의록 하나에 결과 파일 하나를 만든다. 같은 이름의 파일이 있으면 덮어쓴다.
- 담당자가 적히지 않은 할 일은 빼지 않고 "담당자 없음"으로 적는다.
- 할 일이 하나도 없으면 빈 파일을 만들지 않고 그렇다고 알린 뒤 정상으로 끝낸다.
- 읽지 못하는 파일은 건너뛰지 않고 오류로 멈춘다(종료 코드 1).

정한 것은 `local_docs/`에 적어 두겠습니다. 다른 폴더가 좋으면 말해 주세요.
```

A round of more than about five questions usually holds some that are cheap to change. Sort it again. When the user says "그만", close at once with your recommendations.

## 4. 끝내기

Close when the answer in step 1 is no. Do not wait until every branch has been visited. Show the close once, as the list of what you decided:

```text
이제 뒤엎을 만한 결정은 남지 않았습니다. 남은 것은 되돌릴 수 있어서 추천값으로 정했습니다.
- 결과는 마크다운 파일 하나로 낸다. 같은 이름의 파일이 있으면 덮어쓴다.
- 담당자가 적히지 않은 할 일은 빼지 않고 "담당자 없음"으로 적는다.
- 읽지 못하는 파일은 건너뛰지 않고 오류로 멈춘다(종료 코드 1).
- 파이썬으로 만들고 외부 라이브러리는 쓰지 않는다.
- 설정은 명령줄 옵션으로만 받는다.
```

- The list is how the user catches a close that came too early. Put every default that shapes the work in it. Start with what the user will meet when they use the result: what each odd case you found in the sample or the data does (a repeated key, a blank value, an entry on one side only), what the result shows and where it goes, and what a failure does, down to the exit status of a command. One line each, with the value you chose. Do not turn it into questions.
- The user waits once. After an answered round, the list opens your reply and the work starts in the same turn. That answer was the start confirmation. Do not ask again. One more wait is allowed for one thing only: a shown default that the answers made you change (section 3).
- When you close without having asked a round, nothing is confirmed yet. Put the list under the 의도 줄 and end with the confirmation line.
- When the user only wanted the thinking tested, the list is the end.
- If the user corrects a line, apply it and go on. Go back to rounds only when the correction reopens a decision that is costly to reverse.

## 5. 결정 기록

The decisions belong to the project, so they pile up in its document folder.

- The folder: a project that already has a `결정-기록.md` or a `local_docs/` folder has its folder. Use it without asking. With neither, ask once, at the end of the first round, with `local_docs/` as the recommendation.
- Write once the close stands: right after a close that does not wait, and after the user's "승인" or correction when it does.
- Append to `결정-기록.md` in that folder. Each decision the user made gets a section: a short title, then one to three sentences on the situation, the decision, and the reason. The defaults share one section.
- Do not touch `.gitignore`. Whether the folder is tracked is the user's to set.
- With no project folder, skip the record.

```text
## 혼자 쓰는 도구로 만든다

혼자 쓸지 팀이 함께 쓸지에 따라 저장 방식과 로그인이 통째로 달라져서 만들기 전에 정했다. 혼자 쓰는 명령줄 도구로 하고 파일에 저장한다.

## 추천값으로 둔 것 (회의록 정리 도구)

되돌릴 수 있어서 묻지 않고 정했다. 파이썬에 외부 라이브러리 없음, 결과는 마크다운 파일 하나, 설정은 명령줄 옵션만.
```
