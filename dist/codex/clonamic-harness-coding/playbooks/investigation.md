---
name: 조사
when: The user asks a specific question about the codebase (how, why, where, are we sure) or wants a recommendation between alternatives, and no code change is asked for. Read-only work that ends in a cited answer.
---

# 조사

You own the answer: plan, route, and write. An investigation is read-only. It ends in a cited explanation or a recommendation, not a code change.

1. **Trace the code the question is about.** For how something works or where it should live, follow `methods/how.md`. For why it is that way, also follow `methods/why.md`.
2. **Write the answer.** An explanation covers, in this order, the overview, the key concepts, how it works, where things live, and the gotchas. Leave out a part that has nothing to say. A decision between alternatives leads with the recommendation, then says what each alternative costs.

Change no code and open no pull request. When the answer calls for a change, say so and stop there. The change is a new request, and it goes to `playbooks/bug-fix.md` or `playbooks/feature.md`.

## 보고

The answer is the report. Cite the files and lines it rests on. Asked "are we sure?", give your real judgment with reasons, and push back when the premise is wrong.

```text
세션은 서버 메모리가 아니라 Redis에 있습니다. 그래서 서버를 다시 띄워도 로그인이 유지됩니다.
로그인하면 `auth/session.ts:34`가 세션을 만들어 Redis에 넣고, 요청마다 `middleware/auth.ts:12`가 쿠키의 id로 꺼내 옵니다.
조심할 건 만료입니다. Redis의 TTL과 쿠키의 만료 시간이 따로 설정돼 있어서 한쪽만 바꾸면 어긋납니다.
세션을 DB로 옮기자는 건 권하지 않습니다. 요청마다 조회가 한 번 늘고, 지금 구조에서 얻는 게 없습니다.
```
