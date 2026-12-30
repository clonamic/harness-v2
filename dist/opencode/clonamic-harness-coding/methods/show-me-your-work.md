---
name: 작업 일지
when: Work is long, multi-phase, or unattended, and someone will review it after stepping away. Keep one append-only log with a row per decision that holds what, why, the evidence, and the result.
---

# 작업 일지

Keep one log. It is a TSV file with one row per decision. Every cell stays on one line, and evidence is a pointer, not prose. Other playbooks and methods send their audit trail here and do not restate the columns.

## 칸

Start the file from `methods/show-me-your-work/decision-log-template.tsv`, which is the header row.

- `ts`: an ISO 8601 timestamp in UTC.
- `phase`: the phase or workstream.
- `decision`: what you chose or did, in one line.
- `why`: the reason in plain words. When a principle drove it, say what it means here, not its name.
- `evidence`: a pointer that proves it: a commit, a PR number, `file:line`, or the path of an artifact, a trace, or a screenshot. Never a paragraph.
- `result`: the outcome, or the state of the exit condition: 통과, 되돌림, 차이 0, 결론 못 냄, 진행 중.

Write the cells in Korean, the way you would tell a teammate: plain words and concrete actions.

```text
ts	phase	decision	why	evidence	result
2026-05-24T09:02:00Z	범위	일의 크기를 먼저 셌다. 컴포넌트 100개쯤	긴 작업을 시작하기 전에 크기를 알려고	commit 3a9f1c2	시작 전에 정할 것 다섯을 찾음
2026-05-24T09:40:00Z	준비	바꾸기 전에 옛 화면을 찍어 뒀다	옛것과 새것을 견줘 달라진 화면을 잡으려고	baseline/	기준 화면 120장 저장
2026-05-24T11:15:00Z	위젯	위젯 스타일을 모양 그대로 옮겼다	변경은 작게, 결과는 똑같게	commit 7c21e0a	화면 차이 0, 테스트 통과
2026-05-24T12:30:00Z	위젯	맡긴 작업을 버렸다. 찍어 온 화면이 비어 있었다	요약을 믿지 않고 실제 파일을 봤다	baseline/widget/	되돌림. 다음 지시를 더 좁게 씀
```

## 무엇을 적는가

Log decision points and checkpoints, not every action: a fork chosen, a unit finished with its check result, a pivot or a revert with what triggered it, a blocker surfaced, a gate you settled yourself. A loop gets one row per pass. Skip the trivial.

## 줄을 더하는 법

- Create the file from the template when it is missing or empty.
- Stamp `ts` with `date -u +%Y-%m-%dT%H:%M:%SZ`.
- Replace tabs and line breaks inside a cell with spaces.
- Put a single quote before a cell that starts with `=`, `+`, `-`, or `@`. Reviewers open this file in spreadsheets, and generated text such as a PR title or a file name must not run as a formula.
- Append only (`>>`). A wrong call gets a new row that supersedes it. Never edit or delete a row.

## 여러 세션이 한 일지를 쓸 때

A run is one conversation, including its later turns and any summary of it. A pickup, a replacement, or a new session is a new run. When a run adds to a log that already has rows, its first row has phase `start`, and so does its first row after another run's `start` row. So when you return to a log in a later turn, read its last rows first to see whether another run wrote since. A `start` row names the `ts` range of the rows before it that this run did not write, and its evidence names this run, by a session id when the environment gives one. Use `start` for nothing else.

## 두는 곳

The log is a working file. Keep it as `decisions.tsv` in the project's document folder (`local_docs/` unless the project already keeps one). Use `decisions-<task>.tsv` in the same folder when several efforts run at once. Do not edit `.gitignore` for it. Commit it only when `할 일` includes commits and the work is ambitious enough that a reviewer needs the trail to trust the result.

Prefer evidence that a committed script produced over a one-off made by hand, per `principles/encode-lessons-in-structure.md`.

## 끝내기 전에

**Audit the log against what happened.** Use this run's own record: the saved conversation when the environment keeps one and says where, otherwise what is still in view, plus git history and the files on disk. Never search other projects' history. Walk this run's rows. Each stretch starts at one of its `start` rows, or at the first row if this run created the log, and ends at the next run's `start` row.

- Every row maps to a real decision or action.
- Each row's evidence resolves and shows what the row claims.
- A fork, a pivot, or an abandoned approach that shaped the work and is not logged is a gap. Add it.

Correct the log, not the story. Never edit or remove a row, even an invented one: add a row that supersedes it, with what happened and a pointer that resolves. Leave other runs' rows alone unless this run's own work shows one is wrong.

**Have another model read the trail.** Start a fresh delegate in the 설계 slot to read the log and the run's record. When that slot runs the model that did the work, use a neighboring slot whose model differs. If none differs, or you cannot tell, keep 설계 and say that the reader shares the model that did the work. Reading your own trail does not count. The reviewer does not redo the work. It flags what the user should look at:

- decisions with weak or missing evidence;
- checks skipped, or claimed without proof in the record;
- choices that look risky in hindsight: premature, widening the scope, covering a symptom;
- gaps a quick read would miss.

In the report the flags go next to what the user has to decide, each pointing at a row or a moment. Say which model read the trail. "짚은 것 없음" is a valid result. Leaving out who read it is not.

```text
일지는 작업한 모델과 다른 모델이 따로 읽었고, 둘을 짚었습니다.
11시 15분 줄은 근거가 커밋 하나뿐이라 화면 비교를 다시 돌려 볼 만합니다. 12시 30분에 맡긴 작업을 버린 뒤 지시를 고쳐 쓴 일이 일지에 없어서 줄을 더했습니다.
```

To read a log in a terminal, run `column -s$'\t' -t decisions.tsv`.
