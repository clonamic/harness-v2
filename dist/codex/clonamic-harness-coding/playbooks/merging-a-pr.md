---
name: PR 합치기
when: The user asks to merge or land an open pull request or a stack of them, and `할 일` names the merge. Merge only a head that was verified, lowest first, and read each merge back.
---

# PR 합치기

You own what lands. A merge reaches outside and is hard to undo, so it happens only when `할 일` names it. Anywhere else it is the 되돌림 gate, and neither `playbooks/opening-a-pr.md` nor `playbooks/babysit.md` covers it.

For a stack, write every outward step into `할 일` before the start confirmation: the merges, moving each next PR onto trunk, and the push that follows the move ("PR 41, 42를 아래부터 합치기, 위 PR을 trunk로 옮겨 다시 올리기"). One confirmation then covers the run.

1. **Check that the proof covers the head.** The change was verified on its matching surface, per `principles/prove-it-works.md`, at a known commit. Passing checks and a bot's approval are not that proof: neither runs the change the way a user would. An author checks what it meant to build. So when this session wrote the code and nobody else has run it, have one fresh delegate in the 작업 slot run it at the head and return a verdict. A change you can hold in your head you run yourself, and the report says the author did the check. If the head moved after the proof (a review fix, a rebase), compare `git patch-id` for the two diffs. The same id keeps the proof. A different one needs a new proof for what changed.
2. **Read merge-readiness** as `playbooks/babysit.md` defines it: open, not a draft, no conflict, no unresolved thread, every check finished and passing, no review asking for changes. A PR that is not ready does not merge. Say what it waits on.
3. **Merge the lowest PR, one at a time.** In a stack, the run you can land is the unbroken row of verified, ready PRs from the bottom. A verified PR above an unverified one waits. Use the merge method the repository's recent merges use, with `gh pr merge <pr>` and `--squash`, `--merge`, or `--rebase` to match. Keep every branch protection in force. Ask for auto-merge only on a head the proof covers, because it lands whatever head is ready.
4. **Read it back.** `gh pr view <pr> --json state,mergedAt,baseRefName` shows `MERGED` with trunk as the base. A merge command can return success when a merge queue only took the PR, and a requested auto-merge is not a merge. A PR whose base is still its parent's branch merged into that branch, not into trunk.
5. **Move the next PR onto trunk**, in a stack. Point it at trunk (`gh pr edit <pr> --base <trunk>`), move its patch onto the merge result, and push with `--force-with-lease`. This is the one change to a branch or a base while the stack lands. Step 1's patch-id rule says whether its proof still stands. Merge it once its checks pass again.
6. **Stop at the ceiling**: the first PR with no proof, or one that is not ready. Report what it needs. A merge that stalls gets its cause found before anything is changed.

Leave branch deletion to the repository's own setting.

## 보고

Say what landed and how you confirmed it, where the run stopped, and what the next PR needs.

```text
PR 41과 42를 아래부터 합쳤습니다. 둘 다 합친 뒤에 다시 읽어서 main에 들어간 것을 확인했습니다.
42는 41이 들어간 뒤 main 위로 옮겨 다시 올렸습니다. 옮기기 전과 패치가 같아서 앞서 한 확인을 그대로 썼고, 검사가 다시 통과한 뒤에 합쳤습니다.
43은 합치지 않았습니다. 결제 화면을 실제로 돌려 본 확인이 아직 없습니다. 그 확인이 끝나면 이어서 합칠 수 있습니다.
```
