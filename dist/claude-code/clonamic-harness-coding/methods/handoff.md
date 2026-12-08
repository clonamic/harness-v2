---
name: 인계 문서
when: Another session or agent will continue this work, because the user asks for a handoff or a pause needs its resume note. Compress the conversation into one note a cold-start reader can act on.
---

# 인계 문서

Write one note that lets a fresh session continue the work with nothing else from this conversation.

- **What goes in.** The 의도 줄 as confirmed, with each `할 일` item marked done, in progress, or not started. What you were doing when you stopped. What is verified and what is not. The current state: branch, worktree, uncommitted files. The first action to take next. The key files. The traps: what failed and why, so the next session does not try it again.
- **Point, do not copy.** Whatever is already written down (a spec, a plan, a decision record, an issue, a commit, a diff, a decision log) gets a path or a link, not a restatement.
- **What to open.** Name the playbook or method the remaining work calls for.
- **Fit the next session.** When the user says what the next session is for, shape the note around that.
- **Redact.** No keys, passwords, tokens, or personal data.
- **Where.** Save it in the project's document folder when it has one (`local_docs/` is the usual name), otherwise in the OS temp folder: `$TMPDIR`, else `/tmp`, or `%TEMP%` on Windows. Do not commit it. Give the user the full path.

```text
결제 재시도 작업 인계.
할 일 다섯 가운데 둘(재시도 로직, 단위 테스트)이 끝났고, 셋째인 실패 알림을 만들다가 멈췄어. 넷째와 다섯째는 시작하지 않았어.
브랜치는 feature/retry고 커밋하지 않은 파일이 넷 있어. 테스트 둘이 깨져 있는데, 알림 템플릿이 아직 없어서야.
다음에 할 일은 src/notify/template.ts를 만들고 깨진 테스트를 다시 돌리는 거야.
웹훅으로 알림을 보내는 방법은 해 봤다가 버렸어. 재시도 때 중복으로 나가. 까닭은 decisions.tsv의 14시 줄에 있어.
이어갈 때는 세션 이어받기 플레이북부터 열어.
```
