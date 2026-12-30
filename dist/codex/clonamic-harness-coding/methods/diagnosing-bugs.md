---
name: 진단 루프
when: A bug needs a reproduction before any theory, or it is flaky and will not reproduce. Build one command that goes red on this bug, shrink it, and test ranked hypotheses against it.
---

# 진단 루프

A discipline for hard bugs. `playbooks/bug-fix.md` runs the fix, and this is the loop it stands on. Sections 1 and 2 are its step 1, section 3 is its step 2, and section 4 feeds its steps 5 and 6. Skip a section only when you can say why.

Before you explore, read the project's glossary and decision records for the area, when it has them (`methods/domain-modeling.md`).

## 비밀을 가린다

You will show commands, output, and captured artifacts. Replace every secret with `<REDACTED>` first. Build the loop against environment variables, so the credential stays in the environment and out of what you show. Captured artifacts carry auth headers, so quote only the lines that carry the signal. If the redacted output is not enough to diagnose, say so.

## 1. 루프를 만든다

This is the method. With a tight pass/fail signal that goes red on this bug, you will find the cause. Bisection, hypotheses, and instrumentation all just consume that signal. Without it, no amount of staring at code will save you. Spend disproportionate effort here. Be aggressive and creative, and refuse to give up.

Ways to build one, roughly in this order:

1. A failing test at whatever seam reaches the bug, at any level.
2. An HTTP script against a running dev server.
3. A command-line run on a fixture input, diffing its output against a known-good snapshot.
4. A headless browser script that drives the UI and asserts on the DOM, the console, or the network.
5. A replayed capture. Save a real request, payload, or event log to disk and replay it through the code path in isolation.
6. A throwaway harness: a minimal subset of the system, with mocked dependencies, that hits the bug path in one function call.
7. A property or fuzz loop. For "sometimes wrong output", run 1000 random inputs and look for the failure.
8. A bisection harness. When the bug appeared between two known states (a commit, a dataset, a version), automate "boot at state X, check" so `git bisect run` can drive it.
9. A differential loop. Run the same input through the old and the new version, or through two configs, and diff the output.
10. A scripted human, as the last resort. When only a person can click, write a small shell script that drives them. Each step prints one instruction and waits for Enter. Each question reads one answer into a named variable. At the end it prints every captured value as `KEY=VALUE` for you to parse. Capture observations only. Signing in is a step the user does, never a value you capture.

Then tighten it. Treat the loop as a product.

- Faster: cache the setup, skip unrelated init, narrow the test scope.
- Sharper: assert the specific symptom, not "did not crash".
- More deterministic: pin the time, seed the RNG, isolate the filesystem, freeze the network.

A 30-second flaky loop is barely better than none. A 2-second deterministic one is a superpower.

**A flaky bug.** The goal is a higher reproduction rate, not a clean reproduction. Loop the trigger 100 times, run it in parallel, add stress, narrow the timing window, inject sleeps. A 50% flake is debuggable and a 1% flake is not, so keep raising the rate. "Flaky" is a claim that needs a run too: repeat the test the same number of times on the base without your change. A test that passes when run alone is not cleared by that.

**Done when** you can name one command that you have already run and seen go red, and that is:

- red-capable: it drives the real bug path and asserts the user's exact symptom, so it goes red on this bug and green once fixed. "Runs without error" does not count;
- deterministic: the same verdict every run, or for a flaky bug a pinned, high rate;
- fast: seconds, not minutes;
- runnable by you, unattended. A human enters only through the script in item 10.

If you catch yourself reading code to build a theory before this command exists, stop. Jumping to a hypothesis is the failure this method prevents.

**When you cannot build one,** do not go on to hypotheses. That is the 방향 gate, because the planned method cannot run. List what you tried and write a 갈림길 카드 that asks for one of three things.

```text
이 버그를 여기서는 재현하지 못했습니다. 로컬 서버, 저장해 둔 요청 재생, 무작위 입력 1000번을 해 봤는데 한 번도 나지 않았습니다.
① 문제가 나는 환경에 제가 들어갈 수 있게 해 준다 (추천): 스테이징이면 충분하다.
② 그때의 기록을 저에게 준다: HAR 파일, 로그, 시각이 찍힌 화면 녹화 가운데 하나. 비밀 값은 가린다.
③ 제가 운영에 임시 로그를 넣게 해 준다: 원인을 찾으면 바로 뺀다.
```

## 2. 재현하고 줄인다

Run the loop and watch it go red. Confirm three things.

- It shows the failure the user described, not a different one nearby. Wrong bug, wrong fix.
- It reproduces across runs, or at a rate high enough to debug against.
- You captured the exact symptom (the error message, the wrong output, the slow timing), so the fix can be checked against it.

Then shrink the reproduction to the smallest scenario that still goes red. Cut inputs, callers, config, data, and steps one at a time, and rerun after each cut. You are done when every remaining element is load-bearing: removing any one turns the loop green. A minimal reproduction leaves fewer parts to suspect, and it becomes the regression test. Do not go on until it is both reproduced and minimized.

## 3. 가설을 세우고 잰다

Write 3 to 5 ranked hypotheses before you test any. A single hypothesis anchors on the first plausible idea. Each one states the prediction that would falsify it: "if X is the cause, changing Y makes the bug disappear, or changing Z makes it worse". A hypothesis with no prediction is a vibe. Sharpen it or drop it.

Show the ranked list to the user in passing. They may know which one just shipped, or which is already ruled out. Do not wait for an answer.

Each probe maps to one prediction. Change one variable at a time.

- Prefer a debugger or a REPL when the environment has one. One breakpoint beats ten logs.
- Otherwise add targeted logs at the boundaries that tell the hypotheses apart. Never log everything and grep.
- Tag every debug log with one unique prefix, such as `[DEBUG-a4f2]`. Cleanup is then a single grep.
- For a performance regression, logs are usually the wrong probe. Take a baseline measurement per `playbooks/perf-issue.md`, then bisect.

## 4. 회귀 테스트와 뒷정리

Write the regression test before the fix, but only at a correct seam: one where the test exercises the real bug pattern as it occurs at the call site. A seam that is too shallow gives false confidence. One caller when the bug needs several is too shallow, and so is a unit test that cannot rebuild the chain that triggered the bug. Among correct seams, take the cheapest. When no correct seam exists, or each one needs infrastructure the suite does not have (the cost bar in `methods/tdd.md`), that is itself a finding: the architecture keeps this bug from being locked down. Report it, and do not write the shallow test. The section 1 loop stays the proof.

At a correct seam, turn the minimized reproduction into a failing test and watch it fail. If you forced the red by mutating code or a fixture, diff against a pristine copy to prove the mutation landed. Apply the fix and watch the test pass. Then rerun the section 1 loop on the original, unminimized scenario. `methods/tdd.md` has the cadence.

Before you call it done:

- the original reproduction no longer reproduces;
- the regression test passes, or the missing seam is in the report;
- every tagged debug log is gone (grep the prefix);
- throwaway harnesses are deleted;
- the hypothesis that proved correct is in the report, and in the commit message when you commit, so the next person learns it.
