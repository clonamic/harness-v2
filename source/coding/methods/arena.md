---
name: 후보 겨루기
when: One attempt at a non-trivial artifact would lock in the wrong shape, or a design is large or contested. Run several candidates on the same task, pick a base, and graft in the strongest parts of the others.
---

# 후보 겨루기

Add the six phases below to the todo list before you start anyone.

## 틀 잡기

Every candidate gets the same prompt, so the prompt is the contract.

1. State the artifact each candidate produces.
2. Derive the rubric: three to six concrete, gradeable criteria for success on this task. It is your tool for the pick. Candidates see only the task.
3. Seat the candidates. Three is the default and two is the floor. Run them in the slot the job belongs to: 깊은 설계 for a design, 깊은 작업 for an implementation. When the grade table gives a neighboring slot a different model, run one candidate there to mix viewpoints. When the slots above and below both differ, use the one below. Seat more for separate design directions. When the work is generation-bound and not judgment-sensitive, keep every candidate in the one slot.
4. Give each candidate its own output location, a git worktree where possible and its own scratch folder otherwise, per `principles/separate-before-serializing-shared-state.md`.

## 내보내기

Start all candidates at once. Each kickoff carries the task, the path to the shared grounding, the candidate's own output path, and an instruction to produce the artifact plus a short rationale that names the alternatives it considered and what it rejected.

If a candidate returns nothing, go on with the rest and note the dropout.

## 교차 심사

When every candidate has finished, start one judge that only reads. Its value is a read that is not yours. Seat it in the 설계 slot. When that slot runs this session's model, use a neighboring slot whose model differs. If none differs, or you cannot tell, keep 설계 and say the judge shares this session's model. While you read for the pick, the judge scores each candidate, by path label, on each rubric criterion and recommends a base.

## 바탕 고르기

Read every candidate end to end before you pick. Score each against the rubric criterion by criterion, not by overall feel, then compare with the judge. Agreement on the base confirms the pick. Disagreement means one of you is biased or the rubric was ambiguous. Read both rationales before you decide.

Pick the base a future maintainer can extend most easily without breaking invariants. When two feel tied, prefer the cleaner boundary or the smaller API, per `principles/laziness-protocol.md`.

## 접붙이기

Walk each losing candidate once more for what is worth porting into the base. Expect one or two things per candidate, not most of it. Fold each graft in by hand, per `principles/redesign-from-first-principles.md`, so the result stays coherent under one mental model. Do not paste mechanically.

If the candidates converge on one shape, that is strong agreement. Note it and take the shared shape with no graft. If they diverge wildly, the frame was under-specified. Reframe and run again instead of averaging.

## 검증

Verify the synthesized artifact like any other output, per `principles/prove-it-works.md`. If verification finds a problem the arena missed, either the frame was wrong (reframe and run again) or a candidate caught it and you missed the graft (go back to grafting). Do not paper over it.

## 결과

One synthesized artifact, and a short account of how it was made: the base and why, the judge's verdict or that there was no judge, each graft with its source candidate, what you rejected and why, any convergence or dropout, and the verification result.

```text
후보 셋 가운데 둘째를 바탕으로 골랐습니다. 모듈 경계가 가장 단순했고, 심사도 같은 후보를 골랐습니다.
첫째에서는 오류를 한 곳에서 바꿔 주는 방식을, 셋째에서는 설정 검증을 가져왔습니다. 셋째의 플러그인 구조는 쓰는 곳이 하나뿐이라 버렸습니다.
합친 결과에 전체 테스트와 실제 요청 세 가지를 돌렸고 모두 통과했습니다.
```
