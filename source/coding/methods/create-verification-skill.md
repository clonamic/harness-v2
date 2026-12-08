---
name: 검증 스킬 만들기
when: A project has no scripted way to prove its UI, CLI, or service works, or the user asks for a skill that drives the app. Generate a project skill that launches the real app, drives it like a user, and captures evidence.
---

# 검증 스킬 만들기

Every serious project needs a scripted way to drive the real app and prove behavior: launch it, exercise a feature the way a user would, and capture evidence. Generate that as a project skill named `verify-<app>`, in the folder this environment loads project skills from. You are writing for the next agent, which reads it cold, mid-task, never having seen the app. Write it per `methods/writing-for-agents.md`, in the language the project's other agent docs use.

## 1. 저장소에서 답을 찾는다

Answer these from the codebase. Ask the user only what you cannot observe.

- **Surface.** What does a user touch: a web UI, a CLI or TUI, a desktop app, an API, a mobile app, a library? With several, pick the primary one and note the rest.
- **Run.** How does the app start locally? Prefer the repo's own documented dev command. Note ports, environment variables, seed data, and auth.
- **Drive.** How can an agent operate it? Existing harnesses come first: browser test specs, expect scripts, PTY helpers, endpoints you can call, a debug port. Only then pick a generic recipe: a browser driver for a web or desktop-web UI, a terminal multiplexer or PTY harness for a CLI or TUI, plain HTTP for a service. A screen gets driven only when the repo or this session has a tool that drives one. With none, record the UI as a surface the skill cannot drive yet, and never present a check on the layer beneath as proof of the UI. Adding a driver the repo lacks is a new dependency: stop at the 방향 gate.
- **Observe.** What evidence can be captured: screenshots, terminal transcripts, response bodies, logs, exit codes, database state?
- **Isolate.** Can two instances run side by side (ports, data directories, profiles)? When they cannot, the generated skill says so. Refusing to drive a shared instance twice beats corrupting the user's session.

When the checkout does not build or start as it is, stop at the 방향 gate and report exactly what fails. A skill written against a broken base teaches wrong steps. When a missing asset that does not matter blocks startup (a static directory the API never serves, a sample config), the generated skill may create it, marked as verification scaffolding, and remove it in cleanup.

## 2. 스킬을 쓴다

Give the skill file the frontmatter this environment requires: the name, and a description that names the app, the surface, and when to reach for the skill. Without it the skill never registers. Then write these sections, each grounded in what step 1 found, with no placeholder left:

- **Launch.** The exact command that starts the app for verification, and how to tell it is ready (a log line, a prompt). It must reach a usable state from an empty data directory, migrations and seed data included. Ready means usable, not that a process answers: a database health check can pass while its init scripts still run. Include teardown. A short-lived CLI or TUI has no server to keep alive, so launch means build once, then start each drive in its own isolated terminal session.
- **Doctor.** One read-only check that answers "is this instance worth driving?": process up, right build, port owned by this run, auth valid. The reader runs it first whenever anything looks off.
- **Drive.** The harness recipe with real selectors and commands from this repo, not examples. Prefer stable handles (accessibility labels, data attributes, prompt strings, route paths) over coordinates and tab order.
- **Evidence.** What to capture for a proof and where it goes, with the proof standards:
  - exercise the real user path, not internal setters or test-only endpoints;
  - capture the action and the resulting state, not only the final screen;
  - verify side effects (files written, rows inserted, messages sent) alongside what is visible;
  - mock only where a production boundary already isolates the external system;
  - when the safe path is a dry run or a test mode, observe what it actually skips (files, network, git refs) and do not trust its name.
- **Cleanup.** How to tear down what the run created. Kill what you started, never by process name. Cleanup removes instances and scratch state, never the evidence: proof artifacts survive teardown in a location the skill names.
- **Helpers.** Every script the skill ships is executable, and the skill body shows how to call it. A helper the reader has to reverse-engineer is not a helper.

## 3. 기능 지도를 심는다

Create `features/README.md` in the skill's folder, plus one file per user-facing feature. Start with the top three to five, found from routes, commands, menus, or docs. Follow the shape of the example: `methods/create-verification-skill/feature-map-example/README.md` is the index, and `methods/create-verification-skill/feature-map-example/create-note.md` and `methods/create-verification-skill/feature-map-example/search.md` are feature files.

Each feature file answers from the user's point of view: what the feature is, how to reach it, how to drive it with the harness, and what observable end state proves it works. Its four sections are `Sub-features`, `How to get to it (user POV)`, `Driving it with <harness>`, and `Gotchas`.

When the seed data lacks a precondition a journey needs, the journey reports a failure and the reason goes in that feature's `Gotchas`. Never weaken a journey to make it pass. The map is the repo's maintained verification source: a proof that drives one convenient entry point is incomplete when the map lists others.

## 4. 넘기기 전에 스킬을 증명한다

Run the generated instructions end to end once: launch, doctor, drive one mapped feature, capture evidence, clean up. One feature is enough. The map exists so later runs cover the rest. After cleanup, confirm the evidence still exists at the named location. A cleanup that eats the proof fails this step. Fix what fails, and run the generated cleanup after every failed attempt too, so nothing strands processes or ports. A generated skill that was never executed is a draft, not a deliverable.

When you proved it in a stand-in for the real target (a container in place of a fresh machine, a local stack in place of a remote one), list every setup step the stand-in did that the target will not. Those steps stay unverified until a run on the real target covers them.

## 보고

Say where the skill lives, which surface it drives and with what, which feature you proved and where its evidence is, and what stays unproven.

```text
노트 앱 검증 스킬을 프로젝트의 스킬 폴더에 만들었어. 기능 셋 가운데 노트 만들기만 실제로 돌렸고, 검색과 보관은 지도만 썼어.
웹 화면은 저장소에 있던 브라우저 테스트 도구로 몰아. 노트 만들기는 띄우기부터 정리까지 한 번 돌렸고, 정리한 뒤에도 증거가 남아 있었어.
컨테이너에서 돌려서, 실제 서버에 필요한 인증서 설치는 확인하지 못했어.
```
