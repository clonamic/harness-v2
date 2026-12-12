---
name: 여러 단계 계획
when: The user asks for a plan, not the build, for a change that lands in several phases or pull requests. The plan file is the deliverable.
---

# 여러 단계 계획

You own the plan, not the code. The plan is a checklist that an owner runs box by box and the user audits from the evidence. Do not implement.

1. **Skip the plan** when the change is one or two files with an obvious approach. Say so and stop.
2. **Settle open questions by prototype** before you write, per `playbooks/prototype.md`. What only the user can settle and is costly to reverse goes to the `clonamic-harness-grill` skill. Default the rest and list it in the plan.
3. **Write the plan file**, in Korean. Put it where the project keeps plans, or in the project's document folder (`local_docs/` unless the project already keeps one). Open with what changes, the phases in landing order, and the dependency graph: which phases are independent and branch from trunk, which wait for which, and the files each may touch. Then one section per phase. One phase is one change with its own evidence, per `principles/sequence-verifiable-units.md`. For a new build, cut the phases as vertical slices per `methods/vertical-slices.md`, so each one runs end to end. Each section has checkboxes for what it depends on, the files it edits, the one change it builds, the result you see, and its verification. Call a phase a pull request only when `할 일` says the work lands as pull requests.
4. **Ask for more than tests.** A phase is verified only when its unit, live, and perf boxes are all checked. Each live box drives the real surface with a concrete scenario and a pass predicate. The perf box names the metric, the probe, the trunk baseline measured first, and the number that fails. A phase that changes an interaction gets one more box: the user looks at the running result before that phase merges. Write it into the plan, so whoever runs the plan puts that stop into `할 일`.
5. **Hand back the plan path and stop.** Execution starts on the user's explicit go.

## 보고

Give the plan path, the phases with their dependencies, the ones that wait for review, and what stays unproven.

```text
검색 개편 계획을 `local_docs/계획-검색-개편.md`에 썼습니다. 구현은 시작하지 않았습니다.
단계는 넷입니다. 1번 색인 구조와 2번 검색 API는 서로 기다리지 않고, 3번 화면은 2번을, 4번 옛 API 삭제는 3번을 기다립니다.
3번은 검색 화면의 동작이 바뀌어서 합치기 전에 직접 보셔야 합니다.
대량 색인 속도의 기준값은 재지 못했습니다. 운영 크기의 데이터가 이 환경에 없어서입니다. 1번의 성능 칸에 먼저 잴 것으로 적어 뒀습니다.
```
