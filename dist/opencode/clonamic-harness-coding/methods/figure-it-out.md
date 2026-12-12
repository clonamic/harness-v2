---
name: 플레이북 짜기
when: No playbook fits, or the work is large, cross-cutting, or will be reviewed after the user stepped away. Design the phases, the gates, and the audit trail before any code.
---

# 플레이북 짜기

When the task matches no playbook, design one. The deliverable before any code is the workflow itself: a sequence of phases that scales rigor to the task, runs the scientific method, and leaves a decision trail the user can audit after stepping away.

Reread the 원칙 lines in the index and open the ones this work will lean on. Then add the phases below to the todo list.

## 틀 잡기

Ground first, then commit. Do not start the run until you can state:

- The definition of done as a falsifiable predicate, per `principles/prove-it-works.md`.
- The scope in numbers: rough units and effort, plus the blockers that grounding surfaced.
- The rigor level, biased high. One-way doors and a high blast radius get more. Reversible, low-stakes steps get less. Rigor is gates and artifacts, not "try harder".

The start confirmation is the one checkpoint a long run gets. Do not add another. If grounding shows the work is not what the 의도 줄 said (several times larger, or needing a different method), stop at the 방향 gate before the run.

## 흐름 설계

Decompose into atomic units that can each land alone. Sequence the riskiest unknown first. Scaffold and verification come before features, per `principles/foundational-thinking.md`.

- Build the verification harness before the work, with the baseline captured from the state before the change, so every check reads as old value against new value.
- For a one-way-door design decision, sketch per `methods/architect.md`, which sends a large or contested one to `methods/arena.md`. Skip it for mechanical work whose shape is already concrete. A second arena over a settled design is over-engineering, per `principles/laziness-protocol.md`.
- Decide what fans out. Parallelize only across seams, and give each worker its own worktree or branch, per `principles/separate-before-serializing-shared-state.md`. Do not over-fan.
- Write the phase list into the todo list and the log. The user audits it afterwards, so do not wait on it.

Then execute. Add the designed steps to the todo list as concrete items, run each under the loop below, and log a row as each step lands instead of saving the trail for the end.

## 루프

Each unit is an experiment. State the hypothesis, make the smallest change, measure against the predicate on the real artifact, keep it if it advanced, and revert it if it did not. Verify each unit before you start the next, per `principles/sequence-verifiable-units.md`.

- Verify by inspecting the artifact, never a self-report. When something passes too easily, suspect the way you observed before you suspect the system.
- Check each delegate's work against the gate yourself. Add one read-only judge only when the diff is too large for you to read. If a worker games the gate, reset and harden the contract. If the gate itself is wrong, fix the gate in its own change. Do not route around it.
- A verdict is 맞음, 틀림, or 결론 못 냄. 결론 못 냄 is not a pass. Do not hide a negative.

## 기록

Keep the decision log per `methods/show-me-your-work.md`. The log plus the diff is what lets the user come back and trust the work. Whether to commit it follows that method.

## 검증과 인계

Check the whole against the predicate on the real product, not only on the harness. A correction you had to make more than once belongs in a gate, a lint rule, a check, or a script, per `principles/encode-lessons-in-structure.md`. Add it when it sits inside `할 일`. Otherwise name it in the report.

## 보고

Say which phases you designed, the rigor level and why, where the decision log is, what is verified against the predicate, and what is still open.

```text
설정 파일을 YAML에서 TOML로 옮기는 일을 다섯 단계로 짜서 끝냈습니다. 확인하지 못한 건 윈도우에서의 경로 처리 하나입니다. 이 환경에 윈도우가 없어서입니다.
되돌리기 어려운 건 저장된 설정을 바꾸는 3단계뿐이라 거기에만 변환 전후 비교를 걸었습니다. 설정 파일 214개가 모두 변환 전과 같은 값으로 읽힙니다.
단계마다 무엇을 왜 정했는지는 작업 일지 `local_docs/decisions.tsv`에 한 줄씩 적어 뒀습니다.
```
