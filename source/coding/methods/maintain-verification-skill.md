---
name: 검증 스킬 점검
when: A project's verification skill or its feature map may have drifted from the app, or the user asks to audit it. Check every feature from source and live, and correct only the skill.
---

# 검증 스킬 점검

A feature map rots the moment the app changes. This is the upkeep pass for a skill made per `methods/create-verification-skill.md`, or any project verification skill with a feature map. The unit of rigor is the feature, not the sentence: cover every feature file from source and exercise every feature live, without proving every bullet.

## 결과는 셋 가운데 하나다

- Clean: every feature got source and live coverage, and nothing needed correcting. You changed nothing.
- Changed: proven corrections to the docs, the harness, or the map.
- Blocked: coverage could not finish, or a proven fix could not be applied safely. Say exactly what blocked it.

## 고치는 범위

Edit only the verification skill's own folder: its skill file, its feature map, and the harness scripts it owns. Never edit product code. When the app no longer does what the map describes, that is either doc drift, which you fix in the map, or a product regression, which you report. Do not paper over a regression in the docs.

## 점검

1. **Locate the target.** Find the project skill whose body has launch and drive sections and a feature map. Several candidates is the 해석 gate: ask which one. With none, stop and say that `methods/create-verification-skill.md` comes first. Do not invent a target.
2. **Tidy the index.** Read the feature map's index and list its sibling files. Fix missing, extra, duplicate, and dead entries. Keep this light. Generate no inventory.
3. **Read the source.** One read-only delegate per feature file, in the 작업 slot, all started together. Each one explains from source how the user-facing feature works, flags likely doc drift with citations, and returns one short live-verification recipe. The return has four parts: feature summary, source entry points, likely drift or none, one recipe. Delegates never drive the app and never edit files. Read a map of one or two features yourself.
4. **Reconcile.** Every feature file has a returned summary. Merge overlapping recipes into as few app states as practical. Spot-check the cited drift, and do not re-prove claims that came back clean. Sweep recent churn for user-facing surfaces the map lacks. Call one missing only with a concrete source path.
5. **Drive it live.** Required even when the source looks clean. You do all the driving yourself. Follow the skill's own launch model: one long-lived instance driven serially for a server or a UI, or a fresh isolated session per drive for a short-lived CLI. Exercise every feature at least once, and hold three invariants through every failure:
   - Never drive an instance you have not health-checked since it last surprised you. Run doctor before the first drive, on each fresh session, and after any failed drive. Where doctor cannot see the failure (a wedged UI on a healthy process), reset to a known state or relaunch.
   - Evidence captured so far survives every cleanup. Check it at its named location.
   - Nothing a drive started outlives its use. Clean the residue of a failed attempt whether the session is stuck, exited, or shared. On a shared instance, clean the residue, not the instance.

   A doctor failure caused by skill drift is drift: fix it inside the edit scope, restart only what the fix invalidated, and retry once before you call the pass blocked. A feature you cannot reach counts as covered only when you name the concrete prerequisite (auth, entitlement, OS, external state) and the route you tried. A prerequisite the map omits is drift. A feature that needs a screen driver this session lacks is not covered, and the pass is blocked on that tool. Tear down after the last drive of the run, re-proofs included. The evidence stays.
6. **Triage.**
   - A wrong or missing user-view description is doc drift. Fix it.
   - Working behavior the harness cannot drive is a harness gap. Fix it under the helpers rule of generation: scripts executable, the call shown in the skill body. Drive every harness fix live again before you keep it.
   - App behavior that is really broken is a product gap. Record it for the user and keep it out of this change.
7. **Close.** Reread every changed file. Commit or open a pull request only when `할 일` names one and the outcome is changed, and then put all the corrections in one.

Keep short run notes (features covered, unreachable prerequisites, confirmed drift, outcome) in a scratch location. Do not commit them.

## 보고

Name the outcome first, then the coverage, the confirmed drift and what you corrected, the product gaps, and anything that blocked the pass.

```text
기능 일곱 가운데 여섯을 소스와 실제 실행으로 확인했고, 어긋난 두 군데를 고쳤어. 결제 화면은 유료 계정이 있어야 들어갈 수 있어서 닿지 못했어.
검색 문서는 단축키가 `/`라고 적혀 있었는데 지금은 `Ctrl+K`야. 지도를 고치고 다시 돌려서 확인했어. 내보내기는 지도에 아예 없어서 새로 넣었어.
보관한 노트가 검색에 계속 나오는 건 문서가 아니라 앱이 틀린 거야. 고치지 않고 여기에 적어 둬.
```
