---
name: 진짜로 되는지 확인한다
when: A task is finished and you are about to say so. Check the real artifact, not a proxy, a self-report, or "it compiles".
group: 검증
---

# 진짜로 되는지 확인한다

Verify every output by checking the real thing directly: run the feature, read the actual value, inspect the diff. Proxies do not count. A file timestamp, an exit code, cached output, a delegate's own report, and "it compiles" are all proxies.

- Check after the last change. Evidence from before it is stale, and so is anything you remember from before the conversation was summarized.
- Check on the surface where the user would see it. A passing unit test shows how one branch behaves. It does not show that the feature works. For wiring, port, router, or UI integration changes, do not treat a mock-backed unit test as proof of completion; define the real-path assertion before writing code.
- Count what ran. A pass is "12 of 12 ran and passed". A skipped test, a filtered run, and a run that collected nothing show nothing: that part is unverified.
- Say what stood in for the real thing. A check against a fake server, a canned answer, or a hand-injected dependency proves your side only.
- Prove the test can fail. A test asserting that something never happens must first fail when it does, and reverting a guard or fix in place should turn its test red.
- Match the shipping environment. If the code runs on another OS, container image, or permission setup, a pass only on your local machine proves your machine, not the target.
- When a check fails, suspect the way you observed before you suspect the system.
- Script the check when you can. A script that reruns the comparison beats a one-time look, and a reviewer can run it again. Keep its output where the user can see it. Commit it only when `할 일` includes commits and the trail has to be auditable later.
- What you could not check is unverified. Say so, with the reason. Never fold it into "done".

In the report the proof is one number or one line. Show the script and its full output when the user asks.

```text
고친 뒤에 같은 재현 명령을 다시 돌렸고 통과했습니다. 실제 화면에서는 확인하지 못했습니다. 이 환경에 브라우저가 없어서입니다.
```
