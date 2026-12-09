# 플레이북 목록

One line per playbook: its name, its file, and the kind of task it is for. Paths are relative to this file's folder. Match the task to one line, open that file, and follow its steps in order. A task that matches no line here may be a named procedure, such as writing a handoff note or reviewing a diff: look in `METHODS.md` before you go on without one.

- **스킬 작성** (`playbooks/authoring-a-skill.md`). The task is to create or change a skill, an instruction file an agent loads by name or by trigger. Covers placing it, writing it, validating it, and testing it.
- **자율 실행** (`playbooks/autonomous-run.md`). Work has to repeat until a checkable condition holds, as when the user says "될 때까지 돌려" or names the condition to reach. "끝까지 해" alone does not pick this playbook: it only lifts the waits, and the task still routes by its kind. Define done as a predicate, then iterate to it.
- **PR 지켜보기** (`playbooks/babysit.md`). An open pull request needs its status read, its review comments answered, or its checks driven to merge-ready. Not for opening a PR, and never for merging one.
- **버그 수정** (`playbooks/bug-fix.md`). Something is broken, throwing, failing, or behaving differently than before, and the user wants it fixed.
- **블라인드 평가** (`playbooks/eval.md`). Testing whether a variant (a prompt, a rule, a skill, a model) changes how an agent behaves. Blinded candidates run one organic task and a blinded judge scores what they produce.
- **기능 추가** (`playbooks/feature.md`). Building new behavior whose goal and approach are already settled: a new capability, option, endpoint, or screen. Not for fixing or reshaping what exists.
- **지표 끌어올리기** (`playbooks/hillclimb.md`). One measurable thing must keep improving toward a target over many attempts, such as a latency, a bundle size, or a pass rate. The loop is one change, one measurement, keep or revert.
- **조사** (`playbooks/investigation.md`). The user asks a specific question about the codebase (how, why, where, are we sure) or wants a recommendation between alternatives, and no code change is asked for. Read-only work that ends in a cited answer.
- **PR 합치기** (`playbooks/merging-a-pr.md`). The user asks to merge or land an open pull request or a stack of them, and `할 일` names the merge. Merge only a head that was verified, lowest first, and read each merge back.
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
