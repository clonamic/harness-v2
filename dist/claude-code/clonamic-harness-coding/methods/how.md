---
name: 동작 설명
when: Explaining how a subsystem works, walking through code before changing it, or deciding where something should live (which package owns it, which layer). Motivation belongs to the why method.
---

# 동작 설명

Answer "how does X work?" by exploring the code. When the scope is ambiguous, state your reading and explore. The user can redirect.

Explore it yourself when the area is a few files. When it spans a subsystem, hand the whole exploration to one delegate in the 설계 slot, with the user's question and this brief:

> You are writing an architectural explanation for a senior engineer who does not know this area. Explore the codebase and explain it so they walk away with a solid mental model, good enough to start working in it with confidence. Read only. Change no file.

The same bar holds when you write it yourself.

Pass the delegate's explanation on with light edits, for clarity and for context from the conversation. Do not rewrite it. You did not read the code it read, so a rewrite adds errors.

For why the code is shaped this way, use `methods/why.md`. For what a change to it would break, use `methods/blast-radius.md`.
