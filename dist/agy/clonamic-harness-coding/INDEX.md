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

**핵심**

- **전제부터 시험한다** (`principles/attack-the-premise.md`). Two or more fixes built on the same assumption have failed the same check. Write the assumption down and test it directly before writing another fix.
- **도구를 만들어서 한다** (`principles/build-the-lever.md`). Any work that is not trivial (edits, migrations, analyses, checks). Build the script, codemod, or generator that does it or proves it, so a reviewer can rerun it.
- **설계안을 여럿 만들어 견준다** (`principles/exhaust-the-design-space.md`). A new interaction or an architectural decision with no precedent in the codebase, or a product choice that depends on feel. Build two or three competing prototypes and compare them side by side before committing.
- **쓰는 사람의 경험을 먼저 둔다** (`principles/experience-first.md`). A product, UX, or feature-scope tradeoff where the easier build gives the user a worse result. Choose the user's experience, and fewer polished features over more rough ones.
- **자료 구조를 먼저 정한다** (`principles/foundational-thinking.md`). Before writing logic for something new. Settle the core types and data structures first, and decide what goes in as scaffold before any feature.
- **가장 작은 변경으로 푼다** (`principles/laziness-protocol.md`). Sizing a change, or tempted to add an abstraction, a layer, or a signal threaded through several calls. Ship the smallest diff that solves the problem, and make each decision in one place.
- **읽는 부담을 줄인다** (`principles/minimize-reader-load.md`). Reviewing or shaping code that is hard to trace. Count the layers between a question and its answer and the state a reader must hold in mind, then cut one or the other.
- **목표 상태로 곧장 간다** (`principles/outcome-oriented-execution.md`). Running a planned rewrite or migration that has explicit phase boundaries. Converge on the target design, and do not write throwaway compatibility code to keep every intermediate step working.
- **처음부터 있던 요구처럼 다시 설계한다** (`principles/redesign-from-first-principles.md`). A new requirement has to go into a design that was built without it. Redesign as if it had been there from day one instead of bolting it on.
- **더하기 전에 뺀다** (`principles/subtract-before-you-add.md`). Deciding the order of an addition, a refactor, or a rewrite. Remove dead code, redundant checks, and stubs first, then build on the simpler base.

**구조**

- **경계에서 검사하고 안은 믿는다** (`principles/boundary-discipline.md`). Placing validation, error handling, or a framework adapter. Guard where data enters the system, trust the types inside, and keep business logic in pure functions.
- **몇 번을 돌려도 같게 만든다** (`principles/make-operations-idempotent.md`). Designing a command, a lifecycle step, or a processing loop that can crash, restart, or be retried. Make it reach the same end state however many times it runs and wherever the last run stopped.
- **부르는 곳을 옮기고 옛 API를 지운다** (`principles/migrate-callers-then-delete-legacy-apis.md`). Introducing a new internal API while callers of the old one still exist. Move every caller and delete the old API in the same wave, with no compatibility layer.
- **도메인을 구조에 담는다** (`principles/model-the-domain.md`). Writing stateful logic, or code that branches a lot or repeats one shape assumption across files. Encode the domain in a data structure instead of scattered conditionals.
- **공유 상태는 줄 세우기 전에 나눈다** (`principles/separate-before-serializing-shared-state.md`). Concurrent actors might write the same file, branch, key, or object. Give each its own target first, and add a lock or an order only when one shared writer is a real invariant.
- **잘못된 상태를 타입으로 막는다** (`principles/type-system-discipline.md`). Designing a type or a function signature in a statically typed language. Make illegal states unrepresentable, give values that share a primitive but differ in meaning their own types, and derive types from the schema that owns the shape.

**검증**

- **숫자를 설명한다** (`principles/explain-the-number.md`). Before you measure, and before you trust, report, or act on a number you measured (a speedup, a regression, a throughput, a latency, an eval result). Name what limits it, and rule out that it measured something other than the work.
- **뿌리 원인을 고친다** (`principles/fix-root-causes.md`). Debugging, or about to add a guard, a retry, or a fallback. Trace the symptom back to the first place the system went wrong and fix it there.
- **진짜로 되는지 확인한다** (`principles/prove-it-works.md`). A task is finished and you are about to say so. Check the real artifact, not a proxy, a self-report, or "it compiles".
- **확인할 수 있는 단위로 나눠서 간다** (`principles/sequence-verifiable-units.md`). Multi-step work (a sweep, a migration, a run of similar edits) and the order of commits and pull requests. Split it into small units that each end in a check, and pass each check before starting the next.
- **구현이 아니라 동작을 테스트한다** (`principles/test-behavior-not-implementation.md`). Writing, changing, or deciding whether to keep a test. Assert what users of the code can observe, so the test fails when that behavior breaks and still passes when only the internals change.

**위임**

- **문맥을 아낀다** (`principles/guard-the-context-window.md`). Context is filling up or is about to (large outputs, long files, repeated reads, planning a fan-out). Send the bulk to delegates and keep summaries, not raw payloads, in the main session.
- **사람을 기다리며 멈추지 않는다** (`principles/never-block-on-the-human.md`). Tempted to ask whether to do something that can be undone. Do it, say why, and let the user correct course after. A change of direction is the exception and stops at the 방향 gate.

**메타**

- **교훈은 구조에 새긴다** (`principles/encode-lessons-in-structure.md`). You are writing the same instruction a second time, or the same correction keeps coming back. Encode it as a lint, a metadata flag, a runtime check, or a script instead of more text.

## 플레이북

Match the task to a playbook, open its file, and follow its steps in order. A task that matches a method line below goes to that method. A small task that matches neither you just do. Only work that is large, cross-cutting, or left to run unattended, and fits no playbook, goes to `methods/figure-it-out.md`.

- **스킬 작성** (`playbooks/authoring-a-skill.md`). The task is to create or change a skill, an instruction file an agent loads by name or by trigger. Covers placing it, writing it, validating it, and testing it.
- **자율 실행** (`playbooks/autonomous-run.md`). Work has to repeat until a checkable condition holds, as when the user says "될 때까지 돌려" or names the condition to reach. "끝까지 해" alone does not pick this playbook: it only lifts the waits, and the task still routes by its kind. Define done as a predicate, then iterate to it.
- **PR 지켜보기** (`playbooks/babysit.md`). An open pull request needs its status read, its review comments answered, or its checks driven to merge-ready. Not for opening a PR, and never for merging one.
- **버그 수정** (`playbooks/bug-fix.md`). Something is broken, throwing, failing, or behaving differently than before, and the user wants it fixed.
- **블라인드 평가** (`playbooks/eval.md`). Testing whether a variant (a prompt, a rule, a skill, a model) changes how an agent behaves. Blinded candidates run one organic task and a blinded judge scores what they produce.
- **기능 추가** (`playbooks/feature.md`). Building new behavior whose goal and approach are already settled: a new capability, option, endpoint, or screen. Not for fixing or reshaping what exists.
- **지표 끌어올리기** (`playbooks/hillclimb.md`). One measurable thing must keep improving toward a target over many attempts, such as a latency, a bundle size, or a pass rate. The loop is one change, one measurement, keep or revert.
- **조사** (`playbooks/investigation.md`). The user asks a specific question about the codebase (how, why, where, are we sure) or wants a recommendation between alternatives, and no code change is asked for. Read-only work that ends in a cited answer.
- **여러 단계 계획** (`playbooks/multi-phase-plan.md`). The user asks for a plan, not the build, for a change that lands in several phases or pull requests. The plan file is the deliverable.
- **PR 열기** (`playbooks/opening-a-pr.md`). The change is verified and `할 일` names a pull request. Shape the branch, the commits, the title, and the body so a reviewer can land it from one read.
- **안전하게 멈추기** (`playbooks/pause-safely.md`). The user tells you to stop or pause in the middle of a task. Stop at a safe boundary and leave a checkpoint that a cold-start session can resume from.
- **성능 문제** (`playbooks/perf-issue.md`). Something is slow or heavy and the user wants it fixed once, with a before and after number. Every fix ties to a measurement, not to a reading of the source.
- **시제품** (`playbooks/prototype.md`). A design or behavior question that throwaway code would settle: which layout, which interaction, which approach, how something really behaves. Also any fork you could settle by running something instead of asking.
- **리팩터링** (`playbooks/refactoring.md`). Changing structure while behavior stays the same, at focused-to-medium size: a rename, an extraction, a module move, a simplification.
- **실행 중 진단** (`playbooks/runtime-forensics.md`). A process is misbehaving right now (spinning, leaking, glitching) and the cause is unknown. Instrument the live process and hand back a cited diagnosis, not a fix.
- **세션 이어받기** (`playbooks/session-pickup.md`). The user points at one earlier session, a handoff note, or a branch and wants that work continued. Read the trail and resume where it stopped, without redoing it.
- **기록 파일 진단** (`playbooks/trace-forensics.md`). A capture already exists (a CPU profile, a heap snapshot, a trace, a spindump) and the question is what it shows. Read the file as a fixed dataset and hand back a cited diagnosis, not a fix.
- **화면 동일성** (`playbooks/visual-parity.md`). Migrating or rewriting UI that must look exactly the same afterward. A screenshot baseline is the spec, and an image diff of zero is the only pass.
- **워크트리 정리** (`playbooks/worktree-cleanup.md`). Disk is filling up or stale git worktrees have piled up, and the user wants them cleared. Audit every worktree before deleting any, and hold whatever git cannot bring back.

## 방법

Named procedures that playbooks and principles call. Open one when its line matches what you are about to do.

- **구조 스케치** (`methods/architect.md`). About to write code that crosses a function boundary, or a fix keeps needing workarounds. Sketch types, signatures, and module boundaries two ways and pick one before any logic is written.
- **후보 겨루기** (`methods/arena.md`). One attempt at a non-trivial artifact would lock in the wrong shape, or a design is large or contested. Run several candidates on the same task, pick a base, and graft in the strongest parts of the others.
- **벤치마크 점검표** (`methods/benchmark-checklist.md`). A performance number is about to be reported or acted on, such as a before and after, a regression claim, a hillclimb harness, or a choice between options. Seven questions check that it measured the work you think it did.
- **영향 범위 점검** (`methods/blast-radius.md`). A change is about to ship, or a small diff is not trusted yet. Find what it could break outside the diff, and prove the one fact its safety rests on by running real code.
- **쉽게 다시 말하기** (`methods/bro.md`). The user did not follow your last message, or asks for it in plain words. Restate it shorter and without jargon, and add nothing new.
- **코드 검토** (`methods/code-review.md`). Reviewing a branch, a pull request, or work in progress against a fixed point. Two readings reported apart: whether the diff follows this repo's documented standards, and whether it matches what was asked for.
- **깊은 모듈 설계** (`methods/codebase-design.md`). Designing or reshaping a module's interface, deciding where a seam goes, or making code easier to test and navigate. Also holds the shared terms (module, interface, depth, seam, adapter) that other texts use.
- **반복 실수 막기** (`methods/correct.md`). The user asks to stop agents repeating mistakes in this repo, or to make a corrected mistake impossible. A repo-wide pass that finds the mistake classes in the history and enforces each with architecture, then types, then a lint, then a test, with docs last.
- **검증 스킬 만들기** (`methods/create-verification-skill.md`). The user asks for a scripted way to prove the app works, or for a skill that drives it. Generate a project skill that launches the real app, drives it like a user, and captures evidence.
- **진단 루프** (`methods/diagnosing-bugs.md`). A bug needs a reproduction before any theory, or it is flaky and will not reproduce. Build one command that goes red on this bug, shrink it, and test ranked hypotheses against it.
- **용어집과 결정 기록** (`methods/domain-modeling.md`). A term is fuzzy, overloaded, or at odds with the project's glossary, or a hard-to-reverse decision was just made. Sharpen the language with the user and write the glossary and the decision records as they settle.
- **플레이북 짜기** (`methods/figure-it-out.md`). No playbook fits, or the work is large, cross-cutting, or will be reviewed after the user stepped away. Design the phases, the gates, and the audit trail before any code.
- **인계 문서** (`methods/handoff.md`). Another session or agent will continue this work, because the user asks for a handoff or a pause needs its resume note. Compress the conversation into one note a cold-start reader can act on.
- **동작 설명** (`methods/how.md`). Explaining how a subsystem works, walking through code before changing it, or deciding where something should live (which package owns it, which layer). Motivation belongs to the why method.
- **적대 검토** (`methods/interrogate.md`). A change or a design needs someone trying to break it, as in an adversarial review, a stress test, a hunt for blind spots, or a contested design. Adversaries attack it, and only failures shown by a run are reported.
- **따라잡기** (`methods/ketchup.md`). The user comes back mid-conversation and asks what happened while they were away. Say what changed since their last message, and lay out every decision waiting on them so they can make it from the reply alone.
- **검증 스킬 점검** (`methods/maintain-verification-skill.md`). The user asks to audit or refresh a project's verification skill or its feature map. Check every feature from source and live, and correct only the skill.
- **주석 걷어내기** (`methods/no-comments.md`). A large diff is about to go to review, or the user asks to clean up the comments in a diff. A fresh delegate deletes every comment that narrates or excuses the code, and you fix the code those comments were covering for.
- **작업 맥락 되살리기** (`methods/recall.md`). The user asks where their recent work on a topic stands across several past sessions, before starting or resuming it. Rebuild the context from conversation history, live state, and the shared record into one short brief.
- **회고** (`methods/reflect.md`). The user asks to reflect on this conversation or to keep what it taught. Mine it for learnings that will last and turn each into a proposed edit to a skill the session used.
- **전문 용어로 다시 쓰기** (`methods/reframe.md`). The user asks what the thing they are building is called, or wants their description rewritten in expert terms. Teach the terms, borrow from neighboring fields that solved it under other names, and rewrite the description.
- **자료 조사** (`methods/research.md`). A question needs facts from primary sources (official docs, source code, specs, first-party APIs) and the reading is long. Delegate the reading and get one cited note file in the project.
- **요청 깊게 다듬기** (`methods/sharpen.md`). The user asks to sharpen or deepen a task or a prompt before it runs. Rewrite the prompt to ask for what a top professional would do, without making the task bigger.
- **작업 일지** (`methods/show-me-your-work.md`). Work is long, multi-phase, or unattended, and someone will review it after stepping away. Keep one append-only log with a row per decision that holds what, why, the evidence, and the result.
- **나눠 돌리기** (`methods/swarm.md`). The work splits into independent slices, or one brief should be raced and the first or best passing result taken as it is. Fan out parallel workers and fold their results into one report. Use arena instead when the results should be grafted into one design.
- **테스트 먼저** (`methods/tdd.md`). The user asked for TDD, a failing test, or a regression test, or the change has an obvious, cheap, local test target. Skip it when the test path is unclear, expensive, or integration-heavy.
- **가르치기** (`methods/teach.md`). The user asks to be taught, or to really understand a change, a subsystem, or a concept. One plain explanation at their pace that blends how it works with why it was built that way.
- **까닭 추적** (`methods/why.md`). Explaining why code is the way it is, such as design rationale, why an option was picked, what led to a regression, a postmortem, or where a threshold came from. Answer from the record of commits and discussions, not from the code.
- **에이전트용 문서 쓰기** (`methods/writing-for-agents.md`). Wording any document an agent reads: a skill and its trigger line, the project's agent instruction file, or a doc reached by a pointer. Reference for what stays in view, what moves behind a pointer, and what to cut.

## 하위 에이전트

The session that received `clonamic-mode on` runs the playbook and owns the result. Review every delegate's diff yourself and write your own summary, except where a method tells you to pass a delegate's text on.

- Delegate when the work earns a brief: several files across modules, a long investigation, or parts that can run side by side. A change you can hold in your head, a function and its test included, you make yourself.
- Start each delegate as `clonamic-harness-worker` when this environment offers an agent type by that name. When it offers none, start a plain delegate in a fresh context. Either way, the first line of its kickoff is `Read <folder>/worker.md before anything else.`, with `<folder>` the absolute path of this file's folder. The rules load only from that file, so they reach a delegate no other way.
- Keep the rest of the kickoff to the goal, the task, the bar, and pointers to files. Do not paste context the delegate can read.
- Pick the slot by the job, then get that slot's model and effort from the `clonamic-harness-grades` skill. On every start, pass as much of the pair as this environment's tool takes. The skill's output names what it does not take. When the status line names a grade, give that grade to the skill's script, and write it into the kickoff so a delegate that starts its own delegates uses the same one.
- Give a fix round, a follow-up, or a retry to a fresh delegate, with the original brief, every later directive, and the earlier report. Resume one only when the work needs state that lives in it.
- A delegate that changes project files, and any panel of several delegates, is a 큰 쓰기 작업. The start confirmation covers it, once. One delegate that only reads, or whose only write is its own note in the document folder, starts without it.
- A delegate hands back at 방향 and 되돌림. Take what it found to the user as a 갈림길 카드.
