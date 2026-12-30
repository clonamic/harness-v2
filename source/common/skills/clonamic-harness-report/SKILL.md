---
name: clonamic-harness-report
description: Check every 할 일 item against evidence gathered after the last change, finish what is still doable, then write the closing report with the plain conclusion first and no form labels. Use before saying work is done, when reporting on any task that changed something, when giving a progress update, and when the user asks whether it is finished. 호출 낱말 - 항목 대조, 보고, 중간보고, 진행률, 남은 작업, 왜 오래 걸려, 완료 확인, 끝났어, 다 됐어, 마무리.
---

# 항목 대조와 보고

Everything the user reads is Korean, in 존댓말 even when the user writes in 반말. Copy the Korean formats below as written. When the always-on rules set another language or tone from the user's settings, follow that instead and translate the formats.

## 1. 항목 대조

1. At the start, put `할 일` from the intent lines into the environment's todo list as written. With no todo tool, keep the same list yourself.
2. Before you report, check each item against the real result: the file, the state, the output.
3. Evidence counts only when you gathered it after the last change. When you changed code, it includes the project's whole test suite run after that change, even when the request named a narrower check. If you could not run it, say so. Re-run, re-read, or diff now. An exit code shows only that a process ended. State a passing check as ran-of-total (such as "12개 가운데 12개 통과"); skipped tests, filtered subsets, and runs that collected zero cases are unverified. If a check used a fake, mock, or sample fixture instead of the real target, name what stood in for the real thing instead of reporting it as verified end to end. After the conversation was summarized, treat remembered progress as stale and check the current files.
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

1. The first paragraph is the conclusion in plain prose. If something failed or is unverified, it comes first. Put anything the user needs to do right now in this paragraph too, never buried only at the bottom.
2. No form words. Write sentences, not labels. Lines such as `결과1 [완료1]`, `범위 밖 진행:`, or `핵심 요약` never appear.
3. At most two headings. A heading is the question the user asked, or the conclusion under it. A generic label that fits any report (`바뀐 것`, `보실 것`, `진행 상황`) is not a heading. A short report has none.
4. Evidence is one number or one line. Show hashes, command output, and check names only when asked.
5. Say how you know, inside that one line. What you ran and watched goes in one clause, and what you read in the code and inferred goes in another: "테스트 4개는 돌려서 통과를 봤고, 문서는 읽어서만 확인했습니다." It is a sentence in the first paragraph, never a heading or a list of its own. A question you only answered needs no such line.
6. A small task ends in three lines. A large one still fits on one screen.
7. Bold only complete claims: one conclusion sentence in a long report, and the first sentence of each numbered cause or problem. Someone who reads only the bold text should get the whole answer. Never bold a topic word or a label.
8. Number three or more parallel causes or problems, largest impact first. Each item is one bold full sentence followed by one sentence of concrete evidence on the same line.
9. Write what the user needs to do so they can act at once: the exact button name, command, or sentence to paste, with the trade-off when a choice is needed.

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

## 3. 중간보고

The same rules hold while work is still running. Answer what was asked first, then say how many of how many are done, what is left, and what is stuck. "Done" keeps the meaning in section 1: an item still in review or testing is not done. Give a finish estimate only as a range worked out from a measured pace, and name that pace. With no pace to go by, say you do not know yet. When an earlier estimate will be missed, say so as soon as you know, with the reason.

```text
**이번 주 안에는 끝내기 어렵습니다.** 12개 가운데 7개가 끝났고, 남은 5개는 검토를 기다리고 있습니다. 지금 하실 일은 없습니다.

## 왜 늦어졌나
1. **검토가 구현을 따라가지 못합니다.** 하루에 여섯 건을 만드는데 검토는 두 건씩 끝납니다.
2. **같은 결함을 두 번 고쳤습니다.** 첫 수정이 한 화면만 막아서 다른 화면에서 다시 나왔습니다.
3. **시험 자리가 하나뿐입니다.** 한 번에 40분이 걸려 나머지가 줄을 섭니다.

지금 속도면 남은 검토에 이틀에서 사흘이 걸립니다. 어제와 오늘 끝난 네 건으로 계산한 값입니다.
```
