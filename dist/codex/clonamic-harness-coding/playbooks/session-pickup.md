---
name: 세션 이어받기
when: The user points at one earlier session, a handoff note, or a branch and wants that work continued. Read the trail and resume where it stopped, without redoing it.
---

# 세션 이어받기

You own the resume point. Read the earlier trail. Do not redo it.

1. **Find the trail.** A handoff or resume note, a decision log, a pushed branch or PR, or the earlier conversation when this environment keeps it and tells you where. Read this project's history only: other projects' conversations are private and unrelated. Read the overview and the last messages first, then scan back for the decision points. Give a long conversation to a delegate in the 문서·대량 반복 slot and keep only its timeline, per `principles/guard-the-context-window.md`.
2. **Rebuild the state.** The branch and worktree, what already landed (`git log`, `git diff` against the base), the open items, the decisions made. The trail is authoritative about what was done and decided. Resist the pull to derive it again. It does not carry the earlier confirmation. Build this session's 의도 줄 from the earlier `할 일`, with the finished items marked, and show it, so the start confirmation and the 되돌림 gate apply again here.
3. **Diff done against planned.** Compare what landed with what was planned and name the resume point. Do not rerun the earlier reproduction or redo finished work. A "verify from scratch" pass treats the trail as untrustworthy.
4. **Route the rest.** Pick the verdict: continue the work, ship a finished recommendation, ratify or override an earlier conclusion, or write up a failed run. Then open the playbook that fits. This playbook ends there, and that one owns the rest.
5. **Check what you inherited.** Before you report an inherited claim as true, check it against the original goal on the real artifact, per `principles/prove-it-works.md`. An earlier "passed" is a self-report, not proof. Checking a claim is not redoing the work.

## 보고

Say where the earlier session stopped, what you inherited and what you redid (ideally nothing), the resume point, and the outcome.

```text
앞 세션은 다섯 가운데 셋까지 끝내고 넷째인 내보내기 기능 중간에서 멈췄습니다. 거기서 이어서 넷째와 다섯째를 마쳤습니다.
앞에서 한 일은 다시 하지 않았습니다. 다만 셋째가 통과했다고 적혀 있던 건 실제로 돌려 봤고, 통과가 맞습니다.
```
