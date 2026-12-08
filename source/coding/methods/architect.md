---
name: 구조 스케치
when: About to write code that crosses a function boundary, or a fix keeps needing workarounds. Sketch types, signatures, and module boundaries two ways and pick one before any logic is written.
---

# 구조 스케치

The last step of design, right before code. Judge shapes in the terms of `methods/codebase-design.md`, and take names from the project's glossary, per `methods/domain-modeling.md`.

1. Trace every system the change touches.
2. Sketch two different shapes for it: types, signatures, and module boundaries. No logic yet.
3. Pick the one where each piece of state has one owner, each task has one way to do it, and callers need to know least.
4. If workarounds keep repeating, redesign instead of patching.

For a large or contested design, run `methods/arena.md` instead of sketching alone.

Stay in the loop while the implementation fills in. A shape that needs a structure change or a dependency outside `할 일` is the 방향 gate. So is a sketch that implementation proves wrong.
