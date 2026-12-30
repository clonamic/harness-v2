---
name: PR 열기
when: The change is verified and `할 일` names a pull request. Shape the branch, the commits, the title, and the body so a reviewer can land it from one read.
---

# PR 열기

Open a pull request only when `할 일` names one. That item covers pushing this branch and opening the PR. It does not cover a force-push, a merge, or a push to any other branch: each of those is the 되돌림 gate.

1. **Isolate the change.** Branch off trunk, in its own worktree when other work shares the checkout. Keep unrelated edits out.
2. **Clean the diff.** Read the whole diff before you commit. Take out leftover probes, debug output, and every edit the change does not need. Strip comments that narrate the change. Do it yourself when the diff is a few files. Run `methods/no-comments.md` when the diff is large or you wrote most of it in this session and a fresh read is worth a delegate.
3. **Shape the commits.** Rebase your unpushed commits into small ones that each land alone, per `principles/sequence-verifiable-units.md`.
4. **Write the title and body.** The title is `type(scope): subject`, naming a real symbol when one carries the change. The body is a one-minute briefing under 40 lines, with the headings below in this order and the empty ones dropped. When the repository's recent PRs use another language or style, follow them.
5. **Open it ready.** `gh pr create --title … --body-file …`, never `--draft`. A follow-up that builds on another PR takes that PR's branch as its `--base`.

```text
## 왜
## 바뀐 것
## 범위
## 버린 대안
## 영향 범위
## 확인
```

`버린 대안` holds only the alternatives a reviewer would otherwise ask about. `영향 범위` follows `methods/blast-radius.md`.

Opening the PR does not start `playbooks/babysit.md` or `playbooks/merging-a-pr.md`. Watching it and merging it are each their own item in `할 일`.

## 보고

Give the link, what the PR holds, and its state right now.

```text
PR을 열었습니다: https://github.com/…/pull/42
날짜 파싱 수정 하나만 담았고, 커밋은 재현 테스트와 수정 둘입니다. 검사는 아직 도는 중이고 결과는 지켜보지 않았습니다.
```
