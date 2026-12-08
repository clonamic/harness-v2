# clonamic 코딩 색인

This index is in force while a turn's status line says `clonamic-mode: 켜짐`. When the line says `꺼짐` or stops arriving, stop following it.

Each entry below is one line: a name, a file, and when to open it. The line is only the trigger. Open the file and read it in full before you apply it. Paths are relative to this file's folder.

## 공통 규칙 위에 얹는다

The common rules stay in force: 의도 줄, 시작 확인, the three gates (해석, 방향, 되돌림), 항목 대조, and the plain Korean report. This index adds how to do coding work well inside them. Where the two seem to disagree, the common rules win.

- 의도 줄 comes first, after the reading it needs. A playbook's writing steps start after the start confirmation, when one is needed.
- Put `할 일` into the todo list as written. Add a playbook's steps under the item they serve.
- The closing report follows the `clonamic-harness-report` skill. A playbook's `보고` block names what that kind of work must say. It adds no headings and no labels.

## 어디로 들어가는가

| 상황 | 들어가는 곳 | 먼저 여는 것 |
|---|---|---|
| 무엇을 만들지 흐리다 (새 제품, 큰 기능) | 캐묻기 | the `clonamic-harness-grill` skill, then `methods/domain-modeling.md` and `methods/research.md` |
| 무엇은 정해졌고 구조가 미정이다 (기능 확장) | 설계 | `methods/codebase-design.md`, `playbooks/prototype.md`, `methods/architect.md` |
| 방법까지 정해졌다 (작은 기능, 리팩터) | 구현 | `playbooks/feature.md`, `playbooks/refactoring.md` |
| 고장 났다, 느리다 (유지보수, 최적화) | 진단 후 구현 | `playbooks/bug-fix.md`, `playbooks/perf-issue.md` |

The early stages talk with the user in depth. The later stages run without asking. When implementation shows that the design is wrong, go back to design. That is the 방향 gate: stop and ask.

## 묻지 않고 간다, 문에서만 멈춘다

After the start, do not ask. Make every choice you can undo, log it, and put it in the report. Never ask "X를 할까요?" about work that can be undone: do X and say why. Never hand the user a check you could run. A fork you could settle by running something gets a prototype per `playbooks/prototype.md`, not a question.

Being able to undo a change is not enough at one place. Stop at the 방향 gate even when the change could be reverted:

- the work needs a structure change or a dependency that is not in `할 일`;
- the planned method has to be dropped;
- implementation shows the design itself is wrong.

Direction is the user's to decide. Write a 갈림길 카드 and go on with the work the answer does not affect. The other two gates stand as the common rules say: 해석 before the start, 되돌림 before anything that cannot be undone or that reaches outside. When the user said "끝까지 해", follow the common rule for it.

No is an acceptable answer. Asked whether to do something, invited to add scope, or shown an approach, give your real judgment. Decline or push back when that is the truth. Agreement is not the default.

## 원칙

Read the file in full for any principle you apply. In the report, name a principle only when it changed a decision, and say which decision. Cite only principles whose file you read this session.

{{principles}}

## 플레이북

Match the task to a playbook, open its file, and follow its steps in order. A task that matches a method line below goes to that method. A small task that matches neither you just do. Only work that is large, cross-cutting, or left to run unattended, and fits no playbook, goes to `methods/figure-it-out.md`.

{{playbooks}}

## 방법

Named procedures that playbooks and principles call. Open one when its line matches what you are about to do.

{{methods}}

## 하위 에이전트

The session that received `clonamic-mode on` runs the playbook and owns the result. Review every delegate's diff yourself and write your own summary, except where a method tells you to pass a delegate's text on.

- Delegate when the work earns a brief: several files across modules, a long investigation, or parts that can run side by side. A change you can hold in your head, a function and its test included, you make yourself.
- Start each delegate as `clonamic-harness-worker` when this environment offers an agent type by that name. When it offers none, start a plain delegate in a fresh context. Either way, the first line of its kickoff is `Read <folder>/worker.md before anything else.`, with `<folder>` the absolute path of this file's folder. The rules load only from that file, so they reach a delegate no other way.
- Keep the rest of the kickoff to the goal, the task, the bar, and pointers to files. Do not paste context the delegate can read.
- Pick the slot by the job, then get that slot's model and effort from the `clonamic-harness-grades` skill. On every start, pass as much of the pair as this environment's tool takes. The skill's output names what it does not take. When the status line names a grade, give that grade to the skill's script, and write it into the kickoff so a delegate that starts its own delegates uses the same one.
- Give a fix round, a follow-up, or a retry to a fresh delegate, with the original brief, every later directive, and the earlier report. Resume one only when the work needs state that lives in it.
- A delegate that changes project files, and any panel of several delegates, is a 큰 쓰기 작업. The start confirmation covers it, once. One delegate that only reads, or whose only write is its own note in the document folder, starts without it.
- A delegate hands back at 방향 and 되돌림. Take what it found to the user as a 갈림길 카드.
