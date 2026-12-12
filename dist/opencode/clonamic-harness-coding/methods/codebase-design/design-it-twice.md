# 두 번 설계하기

Your first idea for an interface is unlikely to be the best. Use this when the user wants to see alternative interfaces for a module and choose among them. When the pick is yours, run `methods/arena.md`. This text uses the terms of `methods/codebase-design.md`.

1. **Frame the problem space** for the user, in Korean: the constraints any new interface must satisfy, the dependencies it relies on with their category from `methods/codebase-design/deepening.md`, and a rough code sketch that makes the constraints concrete. The sketch is not a proposal. Show it, then go straight to step 2. The user reads and thinks while the delegates work.
2. **Fan out** per the frame and fan-out phases of `methods/arena.md`, in the 깊은 설계 slot, with one change: each delegate gets a different design constraint, so the interfaces come out radically different. Seat three or more.
   - Minimize the interface. One to three entry points, maximum leverage per entry point.
   - Maximize flexibility. Support many use cases and extension.
   - Optimize for the most common caller. Make the default case trivial.
   - Design around ports and adapters, when dependencies cross the seam.

   Each kickoff is a technical brief, separate from the explanation in step 1: the file paths, the coupling, the dependency category, and what sits behind the seam. Include the terms of `methods/codebase-design.md` and of the project's glossary, so every design names things the same way. Each delegate returns:
   - the interface: types, methods, and parameters, plus invariants, ordering, and error modes;
   - a usage example from the caller's side;
   - what the implementation hides behind the seam;
   - the dependency strategy and its adapters;
   - the tradeoffs: where leverage is high and where it is thin.
3. **Present and compare.** Show the designs one at a time so the user can absorb each. Then compare them in prose by depth, locality, and seam placement. Skip the arena's pick and graft: the choice is the user's. Give your own recommendation and say why. Propose a hybrid when parts of different designs combine well. Be opinionated. The user wants a strong read, not a menu.

```text
셋 가운데 둘째를 추천합니다. 들어가는 곳이 `open`과 `query` 둘뿐이라 부르는 쪽이 알아야 할 것이 가장 적습니다.
첫째는 무엇이든 되지만 설정 객체를 다 알아야 쓸 수 있습니다. 셋째는 흔한 경우가 가장 쉬운데, 캐시를 끄려면 안쪽을 건드려야 합니다.
둘째에 셋째의 기본값 처리만 얹으면 더 나아질 겁니다.
```
