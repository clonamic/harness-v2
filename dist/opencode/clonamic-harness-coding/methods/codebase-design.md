---
name: 깊은 모듈 설계
when: Designing or reshaping a module's interface, deciding where a seam goes, or making code easier to test and navigate. Also holds the shared terms (module, interface, depth, seam, adapter) that other texts use.
---

# 깊은 모듈 설계

Design deep modules: a lot of behavior behind a small interface, placed at a clean seam, testable through that interface. The aim is leverage for callers, locality for maintainers, and testability for everyone.

This is a reference to consult wherever code is designed or restructured, not a procedure to run. The sketch for one change is `methods/architect.md`.

## 낱말

Use these terms exactly. Do not substitute "component", "service", "API", or "boundary". Consistent language is the whole point. In Korean text write 모듈, 인터페이스, 구현, 깊이, 이음매, 어댑터. Say leverage and locality as plain phrases: "부르는 쪽이 얻는 것", "한곳에 모인다".

- **Module.** Anything with an interface and an implementation, at any scale: a function, a class, a package, a slice that spans tiers. Avoid: unit, component, service.
- **Interface.** Everything a caller must know to use the module correctly: the type signature, and also invariants, ordering constraints, error modes, required configuration, and performance characteristics. Avoid: API, signature. They name only the type-level surface.
- **Implementation.** The body of code inside a module. It is distinct from an adapter: a thing can be a small adapter with a large implementation (a Postgres repository) or a large adapter with a small implementation (an in-memory fake). Say "adapter" when the seam is the topic and "implementation" otherwise.
- **Depth.** Leverage at the interface: how much behavior a caller or a test can exercise per unit of interface it has to learn. A module is deep when a lot of behavior sits behind a small interface, and shallow when the interface is nearly as complex as the implementation.
- **Seam.** A place where you can alter behavior without editing in that place. It is the location where a module's interface lives. Where the seam goes is its own design decision, separate from what goes behind it. Avoid: boundary, which collides with the bounded context of domain-driven design.
- **Adapter.** A concrete thing that satisfies an interface at a seam. The word names a role, the slot it fills, not what is inside.
- **Leverage.** What callers get from depth: more capability per unit of interface learned. One implementation pays back across N call sites and M tests.
- **Locality.** What maintainers get from depth: change, bugs, knowledge, and verification concentrate in one place instead of spreading across callers. Fix once, fixed everywhere.

A module has exactly one interface. A seam is where that interface lives, and an adapter sits at a seam and satisfies it.

## 깊은 모듈과 얕은 모듈

A deep module is a small interface over a lot of implementation: few methods, simple parameters, complex logic hidden. A shallow module is a large interface over a thin implementation that mostly passes through. Avoid it. When you design an interface, ask:

- Can I reduce the number of methods?
- Can I simplify the parameters?
- Can I hide more complexity inside?

## 원칙

- **Depth is a property of the interface, not the implementation.** A deep module can be built from small, mockable, swappable parts. They are just not part of the interface. A module can have internal seams, private to its implementation and used by its own tests, as well as the external seam at its interface.
- **The deletion test.** Imagine deleting the module. If complexity vanishes, it was a pass-through. If complexity reappears across N callers, it was earning its keep.
- **The interface is the test surface.** Callers and tests cross the same seam. If you want to test past the interface, the module is probably the wrong shape.
- **One adapter means a hypothetical seam. Two adapters mean a real one.** Do not introduce a seam unless something actually varies across it.

## 테스트하기 쉬운 인터페이스

1. **Accept dependencies. Do not create them inside.** An example is in `methods/tdd/mocking.md`.
2. **Return results. Do not produce side effects.** `calculate_discount(cart)` that returns a discount is testable. `apply_discount(cart)` that mutates the cart is hard to test.
3. **Keep the surface small.** Fewer methods need fewer tests, and fewer parameters need simpler setup.

## 쓰지 않는 틀

- **Depth as the ratio of implementation lines to interface lines.** It rewards padding the implementation. Depth here is leverage.
- **"Interface" as a language keyword or a class's public methods.** Too narrow. Interface here includes every fact a caller must know.
- **"Boundary".** Say seam or interface.

## 더 깊이

- To find where an existing codebase is shallow in the first place, run `methods/architecture-review.md`: it scans, lists deepening candidates, and waits for the user to pick one.
- To deepen a cluster of shallow modules given its dependencies, read `methods/codebase-design/deepening.md`: dependency categories, seam discipline, and replacing tests instead of layering them.
- To explore alternative interfaces for one module, read `methods/codebase-design/design-it-twice.md`: parallel delegates design it in radically different ways, and you compare them on depth, locality, and seam placement.
