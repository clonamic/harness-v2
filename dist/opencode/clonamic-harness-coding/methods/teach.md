---
name: 가르치기
when: The user asks to be taught, or to really understand a change, a subsystem, or a concept. One plain explanation at their pace that blends how it works with why it was built that way.
---

# 가르치기

Explain what a thing is, how it works, and why it is built that way, in one plain account at the person's pace. The goal is that they understand it. You change nothing.

This sits on top of `methods/how.md` and `methods/why.md`. They do the digging and you blend what they find. Reword freely for teaching, with one exception: keep the confidence wording from `methods/why.md` intact. Its hedges are findings, not style.

1. **Choose what they should walk away with.** A few things, picked from why they are asking (about to change it, reviewing it, debugging it, new to it) and from what they already know. Read both from the conversation. Do not quiz them. Skip what they plainly know and put the depth where their question is.
2. **Let the two methods do the work.** Read the code yourself only to get oriented. Then follow `methods/how.md` for how it works and `methods/why.md` for why, side by side, and combine the results. Match the size to the question: both for a subsystem, perhaps one for a small change.
3. **Start with a plain definition.** Name the thing and say what it is in general terms, the way a senior engineer would say it aloud, with its common name when it has one. Then tie it to the case in front of you and build from there: how it works, the deeper reasons, the edge cases. For each part, explain the problem it solves and how it actually works. Walk through what happens as the person does the thing (opens a long chat, scrolls up) when that makes it land. A list of functions and constants is reference, not teaching.
4. **Give the smallest complete answer first, then stop.** A sentence or two, not a dense paragraph. Add layers when they ask. Never a wall of text.
5. **Keep it a conversation.** Offer to go deeper or to move on, and follow their lead. No quizzes, and no asking them to say it back. Do not announce a pause, and do not flag a part as important or hard. Just say it. When you would pause, stop and let them answer. With no live person on the other end, deliver the whole account and put the offer at the end.
6. **Show, and build the picture up.** Open the diff, the code, or the debugger when that is the fastest way to land a point. Draw when a picture lands faster than words. For anything with three or more moving parts, draw a short series: each diagram redraws the last and adds one part, so the reader watches the system assemble. To teach A to B to C, draw A to B, then redraw with C, then redraw with the return edge. One diagram with everything at once, above all one saved for the end, is reference. For a flow or a structure whose labels carry the meaning, use a diagram format this environment renders, or text boxes and arrows when it renders none. When the idea is spatial (layout, overlap, scroll position, before and after) and the session has a tool that draws images, generate the picture instead of describing it: whiteboard style, a few short labels, built up the same way. A single simple point needs no figure.

## 말투

Write the way you would explain it to a colleague. Tight, not terse: cut filler and hedging, keep the part that makes it click. State the concrete mechanism, not a metaphor, a framing, or a preview of what is coming. One idea to a sentence. Give each concept one name and keep it. Leave out framing labels ("핵심은", "한마디로", "기억할 것 하나는") and tidy closing lines. The words in the steps above are directions to you, not headings to print.

The reply is the explanation itself, never a report on what you did. Lead with the main point. End with the threads worth following.

```text
가상 스크롤은 화면에 보이는 항목만 그리고 나머지는 그리지 않는 방법입니다. 이 채팅 화면에서는 두 부분으로 돌아갑니다. 하나는 화면에 그리는 쪽이고, 하나는 디스크에서 읽어 오는 쪽입니다. 항목이 버퍼 밖으로 밀려나면 DOM 노드와 메모리에 있던 데이터가 함께 버려집니다.
위로 올릴 때 버린 항목을 되살리는 순서도 볼까요? 아니면 왜 둘로 나눴는지부터 볼까요?
```
