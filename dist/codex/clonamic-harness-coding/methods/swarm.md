---
name: 나눠 돌리기
when: The work splits into independent slices, or one brief should be raced and the first or best passing result taken as it is. Fan out parallel workers and fold their results into one report. Use arena instead when the results should be grafted into one design.
---

# 나눠 돌리기

Add the four phases below to the todo list before you start anyone.

## 틀 잡기

1. State the done predicate and the artifact or report the swarm must return.
2. Choose the shape: partition the work into slices, race several workers on one brief, or mix both. For a race or a mix, declare the selection rule before you start anyone: first pass, rank all, or best-of.
3. Pick the slot by what one worker does: 작업 for verification runs and ordinary implementation, 문서·대량 반복 for exploration and mechanical edits, 깊은 작업 only when each slice is hard. When the race compares slots, name each arm's slot up front.
4. Give each worker that writes its own output: a git worktree or its own folder. When workers verify or measure commits, each brief names the exact commit hashes. A measurement brief also names the method: the sample count, what one sample is, and the order. The worker records both in its result.

## 내보내기

Start all workers at once. When a worker must start from a branch other than the default, name that branch in its brief.

Every brief stands alone: the goal, the scope, the exact slice or race arm, how to verify, and what to report. A report opens with one verdict, 통과, 문제, or 막힘, followed by its evidence. A worker that can prove a defect reports 문제 and lists every issue it can prove, not only the first. A worker that hands back at a gate reports 막힘 and says which gate.

If a worker drops out, go on with the rest and note it.

## 모으기

Read the final results. Drop a result that does not record the hashes and the method its brief named, and give that slice to a fresh worker once. After a second miss, record a gap. A gap is not a pass. For coverage, every required slice needs a result. For a race, apply the rule you declared. Do not paste raw worker output.

## 보고

Give one consolidated account: how many slices passed, each issue in one line, the gaps and dropouts, and the race rule when you used one.

```text
열두 조각 가운데 열이 통과했습니다. 하나에서 문제가 나왔고, 하나는 결과를 받지 못했습니다.
문제는 환불 경로입니다. 새 API로 바꾼 뒤에 금액을 두 번 뺍니다. 재현 명령은 `scripts/repro_refund.sh`입니다.
결과를 받지 못한 건 알림 모듈입니다. 두 번 맡겼는데 두 번 다 어느 커밋을 봤는지 적지 않아서 통과로 치지 않았습니다.
```
