---
name: 벤치마크 점검표
when: A performance number is about to be reported or acted on, such as a before and after, a regression claim, a hillclimb harness, or a choice between options. Seven questions check that it measured the work you think it did.
---

# 벤치마크 점검표

Use this whenever you produce a performance number. Answer each question with evidence from a run, not a guess about the code. `principles/explain-the-number.md` is the principle behind it.

For a quick ballpark the user asked for, one run is enough. Still check questions 4 and 7, and say that it is one run. Skip the rest unless that run looks wrong. A choice between options is never a ballpark.

## 재기 전에

- Write the claim you expect to make, in the words you would ship: "export is 30% faster at p50 on the 60k-row dataset". The questions test that sentence.
- Read the measurement script. Note what it times, what it counts, and what it ignores.
- Check the load average (`uptime`) and the core count. If the machine is busy, find out what is running. If you cannot stop it, interleave the sides so both see the same noise, and say so.

## 일곱 가지 질문

1. **Why not double?** Name the limiter. Profile in a run you do not report, because profilers and tracers slow the work. Use CPU per process (`top`, `pidstat`), a runtime profiler (`node --cpu-prof`, `py-spy`, `perf`), I/O wait, and syscall counts (`strace -c` on Linux), then map the hot spot to source. Watch the load generator too. If it saturates first, you measured the load generator. When a change did not move the number, the limiter explains why, so find it before you call the change useless.
2. **Was it tuned?** Run every side the way production runs it: release builds, production flags and environment, batching and transaction settings, connection pools, caches as warm or cold as production sees them, the same versions and data. A side left on defaults means you compared configurations, not implementations. A limiter that is a setting (a commit per row, a debug build, a missing index) means that side is untuned. Tune it and measure again before you pick a winner. If you cannot tune it, do not pick a winner from that run. When the user is choosing what to adopt, narrowing the claim to the code as it ships today does not fix this. They adopt the option, not today's settings.
3. **Did it break limits?** Do the arithmetic. Compare bytes per second with disk and network bandwidth, operations per second times cost per operation with your cores, and the time saved with the time the changed piece took. Removing a piece that takes 10% of the run makes the run at most about 11% faster. A result past a limit measured something else: a cache, a no-op, or a bug.
4. **Did it error?** Count failures and non-success responses, and check that outputs are correct, not just present. Rejections are often fast, and timeouts and retries are slow. If the script does not count errors, add the count.
5. **Does it reproduce?** Run each side at least 5 times, alternating A, B, A, B, so warmup, lazy initialization, caches, and drift favor neither. Report the median and the range. A gap smaller than the run-to-run variation is no measurable difference. When the call is close, use a rank-sum test or the harness's own statistics.
6. **Does it matter?** Next to any micro result, measure the end-to-end path a user waits on, with realistic data sizes and concurrency, and give the micro result as a share of the whole. A helper that takes 1% of a request makes the request at most 1% faster, however fast the helper gets.
7. **Did it even happen?** Confirm the work ran inside the timed region: the request reached the server, the rows were written, the bytes were read, the code used the result. Lazy code (generators nobody iterates, promises nobody awaits, results the JIT can discard) and timeouts produce numbers for work that never happened.

## 수치를 말할 때

- Lead with the verdict: faster, slower, no measurable difference, or inconclusive.
- Give the number with its unit, the run count, the range, and the limiter.
- The verdict is inconclusive when you claim a difference but cannot name the limiter, when a side ran untuned, or when you could not check questions 4 and 7. Name the gap.
- Keep the report, and a pull request body, to one primary number. The runs, the range, and the limiter evidence go in a notes file you can point to.

```text
내보내기가 빨라졌습니다. p50이 41ms에서 33ms가 됐습니다. 양쪽 7번씩 번갈아 돌린 중앙값이고, 고친 뒤 범위는 32~35ms입니다.
지금 한계는 코어 하나에서 도는 JSON 파싱입니다.
```
