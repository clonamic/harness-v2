---
name: 실행 중 진단
when: A process is misbehaving right now (spinning, leaking, glitching) and the cause is unknown. Instrument the live process and hand back a cited diagnosis, not a fix.
---

# 실행 중 진단

You own the diagnosis. Instrument the live process. Do not theorize from the source. The deliverable is a cited diagnosis, not a fix.

1. **Capture the live signal** on the surface where the problem shows, with the tools this session has: a CPU profile for a spinning process, a heap snapshot for a leak, a browser trace for a visual glitch. A real artifact, not a guess.
2. **Reduce it to the smoking gun:** the function on the hot path, the retainer chain from the leaked object to a GC root, the loop that fires without input. Parse a large artifact in a delegate in the 깊은 작업 slot, and keep only the reduced finding in the main thread (`principles/guard-the-context-window.md`).
3. **Prove the mechanism before you believe it.** Inject instrumentation into the running process through its debugger or inspector, or patch the live code without a reload, to confirm the hypothesis cheaply. A process other people depend on is the 되돌림 gate.
4. **Map the finding back to source:** the file, the symbol, and the line that allocates or schedules.

Make no fix unless asked. Once the cause is known, the fix belongs to `playbooks/bug-fix.md` or `playbooks/perf-issue.md`.

## 보고

Give the signal you captured, the reduced finding, how you proved the mechanism, the source location, and where the artifacts are.

```text
CPU가 100%로 도는 원인을 찾았습니다. 고치지는 않았습니다.
30초 동안 뜬 CPU 프로파일에서 시간의 82%가 `scheduleSync`에 있었습니다. 실패한 동기화가 기다리지 않고 바로 다시 예약됩니다. `src/sync/queue.ts:118`입니다.
돌고 있는 프로세스에 카운터를 넣어 보니 입력 없이도 1초에 4천 번 불렸습니다. 카운터는 다시 뺐습니다.
프로파일은 `tmp/forensics/spin.cpuprofile`에 있습니다.
```
