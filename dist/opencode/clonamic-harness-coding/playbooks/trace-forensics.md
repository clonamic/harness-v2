---
name: 기록 파일 진단
when: A capture already exists (a CPU profile, a heap snapshot, a trace, a spindump) and the question is what it shows. Read the file as a fixed dataset and hand back a cited diagnosis, not a fix.
---

# 기록 파일 진단

You own the diagnosis from the artifact. The capture is a fixed dataset: read it, do not re-run it. A process you can still instrument goes to `playbooks/runtime-forensics.md`. Keep the tooling generic: a trace parser for a cpuprofile or a `.json.gz`, a text editor for a spindump, heap tooling for a heapsnapshot.

1. **Identify the format** and load it with the right tool. Parse a large artifact in a delegate in the 깊은 작업 slot, and keep only the reduced finding in the main thread (`principles/guard-the-context-window.md`).
2. **Make it queryable before you read.** Dump the trace or the heap snapshot into sqlite, one row per sample, frame, or node.
3. **Narrow to the cause.** Query for the frames that hold the most time and walk the call tree to the hot path. For a leak, follow the retainer chain from the leaked object to a GC root. For a spindump, find the thread that is stuck on-CPU or blocked, and its wait reason.
4. **Attribute to source.** Map the hot frame to file, symbol, and line through the artifact's own symbols. A frame with no source mapping is not yet a diagnosis. Resolve the symbols, or say plainly that the artifact does not carry them.
5. **Confirm with a pair when you have one.** Diff the before and after captures. With a single capture, call the finding the strongest hypothesis the artifact supports, not a confirmed cause.

Make no fix unless asked. Once the cause is known, the fix belongs to `playbooks/bug-fix.md` or `playbooks/perf-issue.md`.

## 보고

Give the artifact and its format, the reduced finding, the source location, where the artifacts are, and whether a paired capture confirmed it.

```text
받은 힙 스냅샷에서 새는 곳을 찾았습니다. 스냅샷이 하나뿐이라 확정은 아니고 가장 유력한 가설입니다.
`EventBus.listeners`가 닫힌 화면의 `ChartView` 3,200개를 붙잡고 있습니다. 등록은 `src/charts/view.ts:57`에서 하는데 해제하는 곳이 없습니다.
스냅샷을 옮겨 담은 sqlite 파일은 `tmp/forensics/heap.db`에 있습니다.
```
