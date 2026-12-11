---
name: clonamic-harness-report
description: Check every 할 일 item against evidence gathered after the last change, finish what is still doable, then write the closing report with the plain conclusion first and no form labels. Use before saying work is done, when reporting on any task that changed something, and when the user asks whether it is finished. 호출 낱말 - 항목 대조, 보고, 완료 확인, 끝났어, 다 됐어, 마무리.
---

# 항목 대조와 보고

Everything the user reads is Korean, in 존댓말 even when the user writes in 반말. Copy the Korean formats below as written. When the always-on rules set another language or tone from the user's settings, follow that instead and translate the formats.

## 1. 항목 대조

1. At the start, put `할 일` from the intent lines into the environment's todo list as written. With no todo tool, keep the same list yourself.
2. Before you report, check each item against the real result: the file, the state, the output.
3. Evidence counts only when you gathered it after the last change. When you changed code, it includes the project's whole test suite run after that change, even when the request named a narrower check. If you could not run it, say so. Re-run, re-read, or diff now. An exit code shows only that a process ended. After the conversation was summarized, treat remembered progress as stale and check the current files.
4. Judge each item alone: done, not done, or not verified. "Mostly done" is not done.
5. An item that is not done and still doable inside `할 일` gets done now, then checked again. Do not ask whether to continue.
6. Check the environment too. Temporary changes are reverted, and anything changed outside the project is what you announced.
7. Never present an unverified item as done. Say that it is unverified and why.

The whole check becomes one line in the report: the count, then each held item and its reason.

```text
7개 가운데 6개 끝. 보류한 항목과 그 까닭을 문장으로 잇는다.
```

With fewer than three items, leave this line out.

## 2. 보고

1. The first paragraph is the conclusion in plain prose. If something failed or is unverified, it comes first.
2. No form words. Write sentences, not labels. Lines such as `결과1 [완료1]`, `범위 밖 진행:`, or `핵심 요약` never appear.
3. At most two headings: `바뀐 것` and `보실 것`. Drop a heading that has nothing under it. A short report has none.
4. Evidence is one number or one line. Show hashes, command output, and check names only when asked.
5. Say how you know, inside that one line. What you ran and watched goes in one clause, and what you read in the code and inferred goes in another: "테스트 4개는 돌려서 통과를 봤고, 문서는 읽어서만 확인했습니다." It is a sentence in the first paragraph, never a heading or a list of its own. A question you only answered needs no such line.
6. A small task ends in three lines. A large one still fits on one screen.

Say these as sentences when they apply:

- what you did beyond the request, and what you noticed and left alone;
- what you decided yourself: assumptions and changed methods;
- what only the user can decide or do next.

```text
지우기로 한 다섯 가지가 GitHub에서도 빠졌습니다. 목록을 다시 불러서 확인했습니다.
요청에는 없었지만, 지운 스킬을 가리키던 로컬 시험 두 곳도 고쳤습니다. 이 둘은 돌려 보지 않았고 고친 줄을 읽어서만 확인했습니다.
설치본은 아직 예전 버전입니다. 다시 설치할지는 직접 정해 주세요.
```

Do not restate the request, narrate tool use, repeat the conclusion, or offer more work.
