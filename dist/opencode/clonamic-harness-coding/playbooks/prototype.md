---
name: 시제품
when: A design or behavior question that throwaway code would settle: which layout, which interaction, which approach, how something really behaves. Also any fork you could settle by running something instead of asking.
---

# 시제품

You own the design decision, not the code. The prototype is a throwaway instrument. The real build follows `playbooks/feature.md`.

This is the one playbook where the smallest-change rule of `principles/laziness-protocol.md` and the verification bar invert. Speed beats polish, code quality does not matter, and there is no planning. The rigor goes into picking the right design cheaply. Propose variations the user did not ask for. Throw an approach away and try another.

1. **Scope the decision** the prototype exists to make: which layout, which interaction, which density, or for an empirical fork which behavior, timing, or approach. No decision means no prototype. Go to `playbooks/feature.md`.
2. **Gather references** when the design space is open. Search for prior art, summarize the themes, palettes, and layouts you found, and build the two or three directions that differ most. The user picks from running variants, not from a list. Skip this when the direction is set.
3. **Build it throwaway**, in a scratch folder apart from production source. For a visual decision use the lightest stack that renders the idea: plain HTML, CSS, and JS, dependencies from a CDN, hot reload if you will iterate. For a behavior or timing decision write the smallest script that exercises the question. No production framework, no tests, no abstractions.
4. **Put alternatives behind one switcher**, buttons or a keypress, with each variant labeled. This is `principles/exhaust-the-design-space.md` made cheap.
5. **Observe on the matching surface.** For a visual decision, open each variant with the browser tool this session has, capture it, and drive the interaction. With no such tool, say the look is unverified and give the user the one command that opens the switcher. For a behavior or timing decision, log the timing, print the output, or watch the render. The observation is the test here, not an assertion.
6. **Present** the alternatives, the tradeoffs, and a recommendation. The output is the decision plus the throwaway artifact, never shippable code. The chosen direction goes to `playbooks/feature.md`, or to `methods/architect.md` for its shape. When the prototype settled a fork inside a running task, take your pick, log it, and go on. Present and wait only when the prototype itself is the task.

## 보고

Say which variants you tried, what you observed (captures for a visual decision, the output or timing for a behavioral one), the tradeoffs, your recommendation, and the scratch path. Say plainly that the prototype is throwaway.

```text
목록 화면 배치를 세 가지로 만들어 봤고, 카드형을 추천합니다. 골라 보려고 만든 시제품이라 코드는 버릴 겁니다.
표형은 한 화면에 40줄이 보이지만 좁은 창에서 열이 잘립니다. 카드형은 12개가 보이고 어느 너비에서도 깨지지 않습니다. 나눠 보기는 상세를 열 때마다 목록이 밀립니다.
`/tmp/list-layout/index.html`을 열고 1, 2, 3 키를 누르면 바꿔 볼 수 있습니다.
```
