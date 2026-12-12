---
name: 안전하게 멈추기
when: The user tells you to stop or pause in the middle of a task. Stop at a safe boundary and leave a checkpoint that a cold-start session can resume from.
---

# 안전하게 멈추기

You own a clean stop. Pause only when the user says so in words. "계속해", "끝까지 해", and "자러 갈게, 계속해" mean the opposite: do not pause.

1. **Stop at a safe boundary.** Finish the current atomic step or back out of it. Start nothing new. Stop delegates that are still running and keep what each had finished.
2. **Take no outward step to pause.** No push and no PR, unless one was already out. A pause is never a reason to pass the 되돌림 gate.
3. **Make the work durable.** When `할 일` includes commits, commit the open edits as one `wip:` commit on the current branch, and say in one line of its body if the tree is broken. When it does not, leave the edits in the working tree and list them in the note.
4. **Write the resume note.** Follow `methods/handoff.md`. When a log from `methods/show-me-your-work.md` exists, point at it and do not repeat it.

## 보고

This is a pause, not the closing report. Say where you stopped, what is on disk and what lives only in this conversation (paths, no diffs), any commit you made and whether the tree is clean, and the first action on resume.

```text
멈췄습니다. 다섯 가운데 둘까지 끝났고, 셋째인 결제 화면은 절반쯤입니다.
고친 파일 넷은 커밋하지 않은 채 작업 폴더에 그대로 있고, 테스트는 지금 두 개가 깨져 있습니다. 이어갈 때 볼 메모는 local_docs/resume-checkout.md에 적었습니다.
다시 시작하면 깨진 테스트 둘부터 보면 됩니다.
```
