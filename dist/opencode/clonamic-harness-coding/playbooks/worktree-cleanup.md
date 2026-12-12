---
name: 워크트리 정리
when: Disk is filling up or stale git worktrees have piled up, and the user wants them cleared. Audit every worktree before deleting any, and hold whatever git cannot bring back.
---

# 워크트리 정리

Nothing reviews this work before it deletes, so the gates below are the review. `할 일` covers removing a worktree whose contents git can restore. Whatever git cannot restore is the 되돌림 gate, one decision per worktree.

1. **Snapshot.** Record `df -h /`. Take every path from `git worktree list --porcelain` and never type one by hand. The first entry is the main worktree: leave it alone.
2. **Audit, read-only.** Build one row per worktree, largest first.

| Column | How to read it |
|---|---|
| size | `du -sh <path>` |
| age | Days since the head commit |
| merged | The head is an ancestor of the branch PRs merge into. Fetch that branch first. The remote's default branch is only a guess at it. A squash merge is not an ancestor, so the PR state is the real signal |
| dirty | From `git status --porcelain`: clean, tracked edits (count them), or untracked files only (count them) |
| remote | Detached, pushed, ahead by N, or no remote branch |
| PR | Number and state for the branch, from one `gh pr list --author @me --state all --limit 1000 --json number,state,headRefName` |
| last use | The newest file change inside it, a process running in it, and the latest conversation that names its path when this environment exposes this project's history. Match the path followed by `/` or a quote, so `app-12` does not match `app-123` |

3. **Sort into buckets.** The first match wins.
   - Tracked edits: hold.
   - An open or draft PR: hold.
   - Used in the last four days: verify.
   - Merged, or its PR merged or closed: safe.
   - Anything else: review.
4. **Treat the bucket as advice.** The sessions the user still has open are the real artifact, and what the user named to keep wins over every bucket. For each "verify" row and any row you doubt, find out whether a live session uses it. Trees that a session started through delegates, for a comparison or a reproduction, are in use even when no session names them. Give bulk history reading to delegates in the 문서·대량 반복 slot. When you cannot tell, it is in use.
5. **Stop at what git cannot restore.** Tracked edits: show the diff and get a decision. Untracked or ignored files (`git status --porcelain --ignored`): name them, and drop only what a build regenerates. An env file or a local database is not that. Commits on no branch, as in a detached worktree: get a decision. In use: hold. Clean, merged, and unused: proceed.
6. **Prune the confirmed set.** Run `git worktree remove <path>` per path. It refuses a tree with edits or untracked files, which is the check you want. Add `--force` only for a path whose leftover files you named and judged disposable. If the folder survives on ignored build output, delete that folder, then run `git worktree prune`. The branches stay, so no commit is lost. Confirm with `df -h /` and a fresh list.
7. **Other space.** Simulators, build caches, and package caches sit outside the project and outside git. Clear them only when `할 일` names them, and never a cache the user said to keep. Otherwise report the largest with their sizes. On a Mac with Xcode the usual wins are `xcrun simctl delete unavailable`, `xcrun simctl --set testing delete all`, old runtimes (`xcrun simctl runtime list`, then `runtime delete <id>`), and `DerivedData`.

## 보고

Give `df -h /` before and after with the space reclaimed, the worktrees pruned, and one line for each one held back with its reason.

```text
워크트리 열넷 가운데 아홉을 지워서 41GB가 비었습니다. 디스크 여유는 12GB에서 53GB가 됐습니다.
남긴 다섯 가운데 둘은 커밋하지 않은 수정이 있고, 둘은 PR이 열려 있고, 하나는 어제까지 쓴 흔적이 있습니다.
수정이 남은 둘은 직접 정해 주세요: feature-export는 파일 셋, fix-login은 파일 하나가 커밋되지 않았습니다.
```
