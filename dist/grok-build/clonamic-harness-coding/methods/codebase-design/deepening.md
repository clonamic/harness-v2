# 깊게 만들기

How to deepen a cluster of shallow modules safely, given its dependencies. It uses the terms of `methods/codebase-design.md`.

## 의존의 종류

Classify the candidate's dependencies. The category decides how the deepened module is tested across its seam.

1. **In-process.** Pure computation and in-memory state, no I/O. Always deepenable. Merge the modules and test through the new interface directly. No adapter.
2. **Local-substitutable.** A dependency with a local stand-in, such as an in-process database or an in-memory file system. Deepenable when the stand-in exists. Test with the stand-in running in the suite. The seam is internal, and the module's external interface gets no port.
3. **Remote but owned.** Your own services across a network. Define a port, an interface at the seam. The deep module owns the logic, and the transport is injected as an adapter: an in-memory adapter in tests, and an HTTP, gRPC, or queue adapter in production. The logic then sits in one deep module even though it is deployed across a network.
4. **True external.** A third-party service you do not control. The deepened module takes it as an injected port, and tests provide a mock adapter.

## 이음매 규율

- One adapter means a hypothetical seam. Two adapters mean a real one. Do not introduce a port unless at least two adapters are justified, typically production and test. A seam with one adapter is only indirection.
- A deep module can have internal seams as well as the external seam at its interface. Do not expose an internal seam through the interface just because tests use it.

## 테스트는 쌓지 않고 바꾼다

- Write the new tests at the deepened module's interface. The interface is the test surface.
- Old unit tests on the shallow modules become waste once those exist. Delete them.
- Assert observable outcomes through the interface, not internal state.
- A test that has to change when the implementation changes is testing past the interface.
