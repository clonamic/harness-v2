---
name: 에이전트용 문서 쓰기
when: Wording any document an agent reads: a skill and its trigger line, the project's agent instruction file, or a doc reached by a pointer. Reference for what stays in view, what moves behind a pointer, and what to cut.
---

# 에이전트용 문서 쓰기

Reference for every document an agent reads. The packaging differs and the writing does not. The goal is predictability: the agent takes the same process on every run. When the document is a skill, also read `methods/writing-for-agents/skill-mechanics.md` for the invocation choice and router skills.

## 포인터

A **context pointer** is a line held in the agent's context that names material outside it and carries the condition for reaching it. A skill's description is one. So is a line in the agent instruction file that names a doc. The pointer's wording, not its target, decides when the agent reaches the material and how reliably. A must-have target behind a weak pointer is a variance bug. Sharpen the wording first. Inline the material only when sharpening fails.

A pointer says what the material is and lists the **branches** that should reach it. A branch is a distinct case the document handles. An always-loaded pointer costs on every turn, so prune it harder than the body:

- Front-load the leading word. The pointer is where it does its triggering.
- One trigger per branch. Synonyms for one branch are one branch written twice.
- Cut identity the body already carries.

## 두 가지 짐

- **Context load** is what always-loaded material costs the agent's window: an instruction-file line, a skill description. It spends tokens and attention every turn, fired or not.
- **Cognitive load** is what the human pays to remember which documents exist and when to reach for each. The human is the index. It is the price of human agency, not a cost to drive to zero: spend it where human judgment matters and remove it where it does not.

Material behind a pointer escapes context load for the price of the pointer's line. Material with no pointer rides on cognitive load alone.

## 정보의 층

A document holds **steps** (ordered actions) and **reference** (definitions, rules, and facts consulted on demand), in any mix. The core decision is where each piece sits on the **information hierarchy**, ranked by how soon the agent needs it:

1. In-file step: what the agent does, in order.
2. In-file reference: consulted on demand. A flat set of peer rules on one rung is fine.
3. Disclosed reference: a separate file behind a pointer, loaded only when the pointer fires. It can be a sibling file or an outside doc any document points at.

Push too little down and the top bloats. Push too much and you hide what the agent needs.

- **Progressive disclosure** moves material down the ladder so the top stays legible. It protects the hierarchy first and saves tokens second. Branching is the test: inline what every branch needs, and disclose what only some branches reach. Reference left among steps buries them and turns following them into a coin flip.
- **Co-location** decides what sits beside a piece. Keep a concept's definition, rules, and caveats under one heading, so reading one brings the others. The result should read like documentation written for the agent. Scattering splits one meaning across places, which is a different fault from duplication.
- **Sprawl** is a document that is too long even when every line is live and unique. Attention thins across it. Disclose reference, and split by branch or by sequence so each path carries only what it needs.

## 단계와 완료 기준

Every step ends on a **completion criterion**, the condition that tells the agent the work is done. Two properties make it a lever.

- Clarity: can the agent tell done from not done? A vague bound ("understanding reached") invites **premature completion**. The steps still visible ahead pull the agent forward, and a clear bound is what resists. Sharpen the bound first. Only when it stays fuzzy and you have seen the rush, hide the later steps by splitting the sequence. Hiding works only across a real context boundary, a handoff or a delegate. An inline call leaves the later steps in view.
- Demand: how much it requires. "Every modified model accounted for" forces thorough work where "produce a change list" does not. Demand drives **legwork**, the digging the wording implies without a step of its own. It binds flat reference too: "every rule applied" sets the same bar there.

The strongest criteria are checkable and exhaustive.

## 나눌 때

A split spends one of the two loads, so the cut has to earn it.

- By sequence: split a run of steps when the later ones tempt the agent to rush the one in front of it. Out of view, they stop pulling. Merging sequences has the reverse risk.
- By invocation, for skills: see `methods/writing-for-agents/skill-mechanics.md`.

## 이끄는 낱말

A **leading word** is a compact concept the model already holds from pretraining, such as "tracer bullet" or "fog of war". Repeat it as a token, never as a sentence, and it anchors a whole region of behavior in a few tokens. A coined word works when you define it, but it recruits no priors and you pay for the definition. Reach for an existing word first.

It anchors twice. In the body it fixes execution: the agent reaches for the same behavior each time the word appears, and inside flat reference it names the class of thing to look for. In a pointer it fixes invocation: when the same word lives in the user's prompts, the docs, and the code, the agent links it to the material. Use the word the user actually types, in the language they type it.

Assume every document carries restatements a leading word would retire, and hunt for them:

- "fast, deterministic, low-overhead" becomes a tight loop.
- "a loop you believe in" becomes red: the loop goes red on the bug or it does not. A fuzzy gate turns into a state you can observe.

**Negation** is the failure beside this lever. A prohibition puts the banned behavior in context and makes it more available. State the target behavior instead ("write one-line comments"), so the banned one is never named. Keep a prohibition only as a hard guardrail you cannot phrase positively, and pair it with the positive target.

## 가지치기

- Keep each meaning in a **single source of truth**, so changing the behavior is a one-place edit. Duplication costs upkeep and tokens, and it inflates a meaning's rank. A leading word repeats a token on purpose. It never repeats the meaning.
- The environment is a source of truth too: package scripts, config files, the directory layout, help output. A document that restates it is a **cache**, and a cache earns its load only when the lookup is expensive. Cache what the agent cannot find by looking: the unwritten convention, the reason behind a choice, the trap no config admits. Leave one-command lookups to the environment, where they cannot go stale.
- Check every line for relevance. A line loses it by never bearing on the task or by going stale. Short documents are easier to keep relevant. Without pruning, the default fate is **sediment**: stale layers settle because adding feels safe and removing feels risky.
- Hunt **no-ops** sentence by sentence. An instruction the model already follows by default pays load to say nothing. The test is whether it changes behavior against the default. Settle a disagreement by running the document, not by debate. When a sentence fails, delete the whole sentence. A leading word can fail the same test: "be thorough" is a no-op when the agent is already thorough. The fix is a stronger word ("relentless"), not a different technique.
