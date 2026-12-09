# 원칙 목록

One line per principle: its name, its file, and when it applies. Paths are relative to this file's folder. Read a principle's file in full before you apply it.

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
