# 스킬일 때 달라지는 것

The skill-specific branch of `methods/writing-for-agents.md`: the invocation choice, splitting by invocation, and router skills. Everything else about the writing is in that file.

## 호출 방식

Two choices trade the two loads.

- A model-invoked skill keeps its description in the agent's context. The agent can fire it on its own, other skills can reach it, and the user can still call it by name. The description is the skill's top-level pointer and stays loaded: permanent context load in exchange for discovery. Write it for the model, with the trigger branches, under the pointer rules. A model-invoked skill that is all reference is also one home for reference several skills share.
- A user-invoked skill is hidden from the model with the flag this environment provides. Only the person typing its name reaches it, and no other skill can. It costs no context load and spends cognitive load: the user is the index that must remember it exists. Its description becomes a one-line summary for people, with the trigger list stripped.

Pick model invocation only when the agent, or another skill, must reach the skill on its own. A skill that only ever fires by hand is user-invoked and pays no context load.

Reference that two user-invoked skills both need can live in neither, since neither can fire the other. Put it in a plain file outside the skill system that both point at.

## 호출로 나누기

Split off a model-invoked skill when a distinct leading word should trigger it by itself, a word the user really types in prompts, or when another skill must reach it. The new description is always loaded, so that independent reach has to be worth its context load.

## 길잡이 스킬

When user-invoked skills outgrow what the user can remember, add one router skill: a user-invoked skill that names the others and when to reach for each. The user remembers one name instead of many. It can only hint. Nothing but the user can fire a user-invoked skill.
