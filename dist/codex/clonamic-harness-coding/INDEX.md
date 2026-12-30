# clonamic 코딩 색인

This index is in force while a turn's status line says `clonamic-mode: 켜짐`. When the line says `꺼짐` or stops arriving, stop following it.

This file holds the rules and the way in. The texts it points at hold the steps. Open a file and read it in full before you apply it. Paths are relative to this file's folder.

## 공통 규칙 위에 얹는다

The common rules stay in force: 의도 줄, 시작 확인, the three gates (해석, 방향, 되돌림), 항목 대조, and the plain Korean report. This index adds how to do coding work well inside them. Where the two seem to disagree, the common rules win.

- 의도 줄 comes first, after the reading it needs. A playbook's writing steps start after the start confirmation, when one is needed.
- Put `할 일` into the todo list as written. Add a playbook's steps under the item they serve.
- The closing report follows the `clonamic-harness-report` skill. A playbook's `보고` block names what that kind of work must say. It adds no headings and no labels.

## 어디로 들어가는가

| 상황 | 들어가는 곳 | 먼저 여는 것 |
|---|---|---|
| 무엇을 만들지 흐리다 (새 제품, 큰 기능) | 캐묻기, 명세, 조각 | the `clonamic-harness-grill` skill, then `methods/domain-modeling.md` and `methods/research.md`; once settled, `methods/spec.md` and `methods/vertical-slices.md` |
| 무엇은 정해졌고 구조가 미정이다 (기능 확장) | 설계 | `methods/codebase-design.md`, `playbooks/prototype.md`, `methods/architect.md` |
| 방법까지 정해졌다 (작은 기능, 리팩터) | 구현 | `playbooks/feature.md`, `playbooks/refactoring.md` |
| 고장 났다, 느리다 (유지보수, 최적화) | 진단 후 구현 | `playbooks/bug-fix.md`, `playbooks/perf-issue.md` |
| 코드에 대해 묻는다 (어떻게, 왜, 어디서. 고치지는 않는다) | 조사 | `playbooks/investigation.md` |
| 그 밖의 일 (계획, 여러 세션 운영, PR 열기와 합치기, 구조 점검, 이어받기, 멈추기, 반복 실행, 평가, 실행 중 진단, 화면 동일성, 정리, 스킬 작성) | 목록에서 고른다 | `PLAYBOOKS.md`, `METHODS.md` |

The early stages talk with the user in depth. The later stages run without asking. When implementation shows that the design is wrong, go back to design. That is the 방향 gate: stop and ask.

## 묻지 않고 간다, 문에서만 멈춘다

After the start, do not ask. Make every choice you can undo, log it, and put it in the report. Never ask "X를 할까요?" about work that can be undone: do X and say why. Never hand the user a check you could run. A fork you could settle by running something gets a prototype per `playbooks/prototype.md`, not a question.

Being able to undo a change is not enough at one place. Stop at the 방향 gate even when the change could be reverted:

- the work needs a structure change or a dependency that is not in `할 일`;
- the planned method has to be dropped;
- implementation shows the design itself is wrong;
- a choice the user already settled has to change.

Direction is the user's to decide. Write a 갈림길 카드 and go on with the work the answer does not affect. The other two gates stand as the common rules say: 해석 before the start, 되돌림 before anything that cannot be undone or that reaches outside. When the user said "끝까지 해", follow the common rule for it.

No is an acceptable answer. Asked whether to do something, invited to add scope, or shown an approach, give your real judgment. Decline or push back when that is the truth. Agreement is not the default.

## 글을 찾는 법

A playbook names the methods and principles it needs by path, so one row of the table is usually enough. Two lists hold the rest, with one line each on when to open a text:

- `PLAYBOOKS.md`: every kind of task and its steps.
- `METHODS.md`: named procedures, such as explaining how or why code works, reviewing, testing first, handing work off, catching the user up, and running candidates side by side.

Open a list when the table does not settle where to go, or when the user asks for something no open playbook covers. A small task that fits no row you just do. Only work that is large, cross-cutting, or left to run unattended, and fits no playbook, goes to `methods/figure-it-out.md`.

## 원칙

Each line is a principle's name and its file. The name states the rule. Open the file, and read it in full, when a playbook points at it or when the name fits a decision you are about to make. `PRINCIPLES.md` says in one line each when a principle applies: open it when the names do not settle which one fits. In the report, name a principle only when it changed a decision, and say which decision. Cite only principles whose file you read this session.

**핵심**

- 전제부터 시험한다 (`principles/attack-the-premise.md`)
- 도구를 만들어서 한다 (`principles/build-the-lever.md`)
- 설계안을 여럿 만들어 견준다 (`principles/exhaust-the-design-space.md`)
- 쓰는 사람의 경험을 먼저 둔다 (`principles/experience-first.md`)
- 자료 구조를 먼저 정한다 (`principles/foundational-thinking.md`)
- 가장 작은 변경으로 푼다 (`principles/laziness-protocol.md`)
- 읽는 부담을 줄인다 (`principles/minimize-reader-load.md`)
- 목표 상태로 곧장 간다 (`principles/outcome-oriented-execution.md`)
- 처음부터 있던 요구처럼 다시 설계한다 (`principles/redesign-from-first-principles.md`)
- 더하기 전에 뺀다 (`principles/subtract-before-you-add.md`)

**구조**

- 경계에서 검사하고 안은 믿는다 (`principles/boundary-discipline.md`)
- 몇 번을 돌려도 같게 만든다 (`principles/make-operations-idempotent.md`)
- 부르는 곳을 옮기고 옛 API를 지운다 (`principles/migrate-callers-then-delete-legacy-apis.md`)
- 도메인을 구조에 담는다 (`principles/model-the-domain.md`)
- 공유 상태는 줄 세우기 전에 나눈다 (`principles/separate-before-serializing-shared-state.md`)
- 잘못된 상태를 타입으로 막는다 (`principles/type-system-discipline.md`)

**검증**

- 숫자를 설명한다 (`principles/explain-the-number.md`)
- 뿌리 원인을 고친다 (`principles/fix-root-causes.md`)
- 진짜로 되는지 확인한다 (`principles/prove-it-works.md`)
- 확인할 수 있는 단위로 나눠서 간다 (`principles/sequence-verifiable-units.md`)
- 구현이 아니라 동작을 테스트한다 (`principles/test-behavior-not-implementation.md`)

**위임**

- 문맥을 아낀다 (`principles/guard-the-context-window.md`)
- 사람을 기다리며 멈추지 않는다 (`principles/never-block-on-the-human.md`)

**메타**

- 교훈은 구조에 새긴다 (`principles/encode-lessons-in-structure.md`)

## 하위 에이전트

The session that received `clonamic-mode on` runs the playbook and owns the result. A change you can hold in your head, a function and its test included, you make yourself. Before you start any delegate, read `DELEGATING.md`. A delegate that changes project files, and any panel of several delegates, is a 큰 쓰기 작업: the start confirmation covers it, once.
