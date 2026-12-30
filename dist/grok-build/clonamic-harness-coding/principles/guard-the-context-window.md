---
name: 문맥을 아낀다
when: Context is filling up or is about to (large outputs, long files, repeated reads, planning a fan-out). Send the bulk to delegates and keep summaries, not raw payloads, in the main session.
group: 위임
---

# 문맥을 아낀다

A full context degrades reasoning, loses detail when the conversation is summarized, and can halt the work. Keep the main session for decisions.

- Cap command output, logs, and search results, and read a targeted range of a huge generated file. For a source file you are about to edit or review, read the whole file or its full needed section in one batched call instead of nibbling 40–80 lines across many turns: repeated round trips resend the entire accumulated context each time. Do not reread a file that has not changed.
- Route what is still bulk to a delegate: a long investigation, a sweep across many files, a large log. Pick the slot by the job. Plain exploration fits 문서·대량 반복.
- Ask for a summary with key evidence coordinates (file paths and line ranges). Keep that in the main session, not the raw payload, and pass those coordinates to the next reviewer so it can batch-read instead of repeating discovery from scratch.
- Size phases and cap scope. Limit the files per phase, set a turn budget, and count what the mechanism itself costs, such as the reading every delegate does at startup.

```text
로그 2만 줄은 직접 읽지 않고 하위 에이전트에게 맡겼습니다. 돌아온 건 실패가 난 세 구간과 줄 번호뿐이고, 그 세 구간만 제가 다시 읽었습니다.
```
