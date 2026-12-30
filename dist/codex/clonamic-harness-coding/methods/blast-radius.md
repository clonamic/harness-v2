---
name: 영향 범위 점검
when: A change is about to ship, or a small diff is not trusted yet. Find what it could break outside the diff, and prove the one fact its safety rests on by running real code.
---

# 영향 범위 점검

Find what a change breaks somewhere else, before it ships. `methods/how.md` says what the code does and `methods/why.md` says why it is shaped that way. This says what it breaks elsewhere.

Listing the callers is not the job. A search finds those in a second. The job is the breakage a search will not show.

Of the three reviews, this one looks outside the diff. `methods/interrogate.md` attacks the change itself, and `methods/code-review.md` reads it against the repo's standards and the spec.

## 써 놓은 글을 믿지 않는다

A writeup that sounds right is worthless. It reads as convincing whether or not it is true. So do not hand back the writeup alone. Find the one or two facts the whole thing depends on, and prove them by running code.

For each fact the safety depends on, get as far down this ladder as is cheap, and say where it stopped.

1. You said so. Worthless on its own.
2. You pointed at the line: a real `file:line`, or the library's own source.
3. You showed the bad case cannot happen. You walked the failure step by step and it does not reach.
4. You ran it: a script or test that calls the real code and fails loudly if you are wrong.
5. You reproduced it in the running app.

Rung 4 is usually one small script that imports the same library the app ships and calls the exact function you are worried about.

## 단계

1. **Read the change.** The diff, the symbols it adds, changes, and deletes, and what it now does differently, including the part the diff does not spell out. Pull the pull request and its commits when there are any.
2. **Find the one fact it is safe because of.** Most changes that look risky are safe because of a single fact, like "this call only drops cache entries that are already dead and does nothing else". If that fact holds, most of the risky cases clear at once. Spend your time here, not on a long list of maybes.
3. **Look where a search stops.** Read the source of the library you call, and check its pinned version and any local patch. Work out when things run: microtasks, unmount and teardown, the framework's own scheduling. Follow what a symbol search misses: the JSON an API returns, a database column, a wire format, another language reading the same bytes, a feature flag, code three hops downstream.
4. **Be honest about each risk.** Give it a real chance of happening and a real cost if it does. Keep the risks you confirmed, and list the ones you checked and cleared separately. Cite a real `file:line`. A search that finds nothing is still an answer. Never make up a caller or an API.
5. **Prove the one fact.** Write a script or test that runs the real code, run it, and keep what it printed.
6. **For a big or wide change, ask more than once.** Put the same question to several delegates, per the 틀 잡기 and 내보내기 phases of `methods/arena.md` only, and merge the answers yourself. Run them in the 설계 slot. When the grade table gives the neighboring slot a different model, run one there, because different models catch different real bugs.

## 돌려주는 것

Say these as sentences, without headings.

- What the change does, including the part that is not obvious.
- The one fact it is safe because of, which rung you got it to, and the proof. If you could not prove it, say it is unproven.
- Each risk: how it breaks, the `file:line`, how likely and how bad, and how to check it.
- What you checked and cleared, and why it is fine.
- The cheapest test or reproduction that would catch the real bug before merge, including the script you wrote.

Strip anything private before the writeup goes anywhere public.

```text
이 변경은 안전하다고 봅니다. 근거는 `evict()`가 이미 만료된 항목만 지운다는 사실 하나고, 앱이 쓰는 버전의 라이브러리 함수를 직접 부르는 스크립트로 확인했습니다.
남은 위험은 하나입니다. 모바일 앱이 같은 응답의 `expires` 값을 읽는데(`app/api/session.ts:41`), 이 값이 비면 로그인이 풀립니다. 일어날 가능성은 낮지만 일어나면 큽니다.
웹 쪽에서 부르는 여섯 곳과 야간 배치는 확인했고 영향이 없습니다.
머지 전에 넣어 둘 만한 검사는 예전 응답을 저장해 두고 `expires`가 있는지 보는 테스트 하나입니다. 제가 쓴 확인 스크립트는 `scripts/check_evict.py`에 있습니다.
```
