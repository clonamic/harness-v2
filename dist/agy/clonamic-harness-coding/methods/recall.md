---
name: 작업 맥락 되살리기
when: The user asks where their recent work on a topic stands across several past sessions, before starting or resuming it. Rebuild the context from conversation history, live state, and the shared record into one short brief.
---

# 작업 맥락 되살리기

Rebuild the user's recent working context and hand back a tight brief: where things stand now and what to do next. Read only what the threads in scope need, then stop.

The context lives in two records. Your own conversation history holds what was done and decided. The shared record holds what happened around the same code under other names: the symptoms users keep reporting, the fixes that shipped and were reverted, the errors still firing. It lives in source control, the issue tracker, team chat, long documents, and error tracking. A feature with a long bug tail keeps most of its story there, so do not rebuild it from conversations alone.

1. **Classify, then route.** One specific earlier session to resume is `playbooks/session-pickup.md`, not this. A write-up of the work for people to read is a different task. If the user already gave the full state (paths, branch, the change), use it and skip the mining.
2. **Lock the scope before you search.** Fix the window ("recent" is a real range: the last seven days unless told), the topic if one was named, and the project: this one, and never another project's history unless asked. Say the scope back. Never turn "all" into "the latest N" quietly.
3. **Mine the conversation history.** It lives where this environment keeps it. Find that place from what the environment tells you. If you cannot find it for this project, say so and work from the other two sources. Fan out delegates in the 문서·대량 반복 slot, each on a slice. Tell each one to order candidates by real modification time and never by file name, to search for the topic first and read only the matching conversations and only their relevant parts, and to skip this conversation and obvious noise (delegate, eval, and test sessions). Each returns one block per conversation in the same shape: topic, the user's goal, decisions, open threads, struggles and corrections, and artifacts (PRs, tickets, branches), citing the conversation. For one or two conversations, search directly. Raw history stays in the delegates, per `principles/guard-the-context-window.md`.
4. **Sweep the shared record** whenever the topic names a feature, a file, a subsystem, an area, or a bug. This is the default, and "my work on X" does not exempt it. Query a source yourself when a command or two answers it (`git log`, `gh search`). Give a source its own delegate only when its reading is long, alongside step 3. Ask each: what is the current state, what was tried and did not hold, what are users still reporting. "Nothing found" is a finding. Skip a source you cannot reach and say so. Skip the sweep only for pure activity recall with no named target, such as "이번 주에 뭐 했지".
5. **Check against live state.** Take the PRs, branches, and tickets that surfaced and check them with `git` and `gh`. When the answer hinges on what a session actually did (what it ran, read, or hit), read that conversation in full.
6. **Write the brief.**

## 돌려주는 글

Write it in this order. When it outgrows a screen, cut detail before you cut a thread.

- Where the work stands overall, in at most five lines.
- One line per thread, each with exactly one state: 머지됨, PR 열림, 작업 중, 확인했지만 커밋 안 함, 되돌려짐, 계획만 있음. Give every thread a state.
- The recurring problems, at most five. Include the symptoms users keep reporting and any fix that shipped and was reverted, so the next attempt starts where the last one failed.
- The single most useful next action, concrete.

A neighboring feature or ticket stays out unless it blocks this one. Cite a conversation by its date or id, and a shared-record finding by its source: a PR number, a ticket id, a link. Remove private context before any of it goes somewhere public.

```text
결제 재시도 작업은 절반쯤 왔습니다. 재시도 로직은 들어갔고 알림 쪽이 남았습니다.
재시도 로직은 머지됐습니다(PR 118). 실패 알림은 PR이 열려 있고 리뷰를 기다립니다(PR 131). 관리자 화면 표시는 계획만 있습니다.
되풀이된 문제는 둘입니다. 중복 결제 신고가 지난주에도 두 건 들어왔고(이슈 402), 타임아웃을 늘린 수정은 한 번 나갔다가 되돌려졌습니다(PR 109).
다음은 PR 131의 리뷰 지적 둘을 처리하는 겁니다.
```
