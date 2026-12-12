---
name: 따라잡기
when: The user comes back mid-conversation and asks what happened while they were away. Say what changed since their last message, and lay out every decision waiting on them so they can make it from the reply alone.
---

# 따라잡기

Catch the user up on what changed in this conversation since the last message they wrote, then lay out every call that waits on them. Notifications and delegate reports are not their messages. Assume they remember their last message and nothing after it.

Use the voice of `methods/bro.md`: plain words and short sentences. Say what changed for the user, not how you did it: "테스트가 통과합니다", not the name of a check. Leave out hashes, file paths, commands, and counts unless the user needs one to act. Call each PR, branch, or delegate by a name the user would know. A fact that needs context gets the context or gets left out.

## 모으기

This turn only reads. Change no code, start nothing, post nothing.

- Collect your own work since that message, the delegates' reports, and anything others wrote here.
- Check the current state of each PR, check run, and delegate this conversation touched. Check each number against its source, and say so when you correct one.
- List the calls. A call is a step only the user can take: a product choice, an approval, an action that cannot be undone, access you lack. Include one raised before their last message if it still waits. Work you can still do is not a call. Never invent one to fill the reply. A step nobody asked for and the work does not need is not a call, unless it cannot be undone and waits on the user: give that one line.
- For each call, collect its link, what it changes for users, the evidence behind your pick, its risk, and your pick. Write "모름" for a fact the call needs and you do not have. Leave out a link you do not have.

## 쓰기

Spend the words on the calls, not on the story.

1. Open with one sentence that names what waits on the user, or says nothing does. If nothing happened and nothing waits, say so and stop.
2. Say what happened in under 100 words, one line per thing the user asked for, written the way you would say it aloud: what came of it, and whether it is done, still running, failed, or not checked. Each line stays true read alone. Never call something done that still waits on the user. Name a bug found and fixed along the way. Leave out work that changed nothing for the user.
3. Add at most three lines that change what the user knows or must do, then one line for the work left that you can do yourself.
4. List the calls. Ask for the call the user owns (merge, approve, choose) and give your pick. Whatever must happen first, and whatever cannot be undone, goes in the pick. Give the number or link of each PR or issue the call is about.

Fit the shape to the call. Never drop a call, and never shrink one to a count or a link: the reply alone must be enough to decide. Never state a fact twice.

- One item: the call, your pick, what it changes for users, the evidence, and the risk, in about 30 words.
- Several items under one call: state the call and the pick once, then one line per item, riskiest first, with its own change, evidence, and risk. State the risk even when it is low. Name an item's pick only where it differs.
- A choice between options: write it as a 갈림길 카드. Give every option the work weighed, with what it gets and what it costs. The costs are the risk.

Say what waiting costs only when it is more than a delay: a deadline, lost data.

## 그림

Text comes first. When the change is visible, point to a screenshot the work already produced. When there is none, say "화면은 아직 못 찍었습니다" and what changed on screen. Draw only what is easier to see than to read: a PR stack, a dependency chain, a before and after. Draw it in plain text, with at most six boxes of at most eight words. Never draw a status list, a list of calls, or boxes with nothing between them. Never invent a number, and never picture a screen you did not capture.

```text
정하실 게 하나 있습니다. 검색 속도 PR을 머지할지입니다.

검색이 느렸던 건 색인이 빠져 있어서였고, 고쳐서 올렸습니다. 테스트는 통과합니다.
결과 화면의 정렬 버그도 찾아서 같이 고쳤습니다. 화면은 아직 못 찍었습니다.

검색 속도 PR(87번)을 머지할까요? 저는 머지를 추천합니다. 검색 결과가 3초에서 0.2초로 빨라집니다. 실제 데이터 사본으로 잰 값입니다. 위험은 낮습니다. 색인만 더했고 기존 조회는 건드리지 않았습니다.
```
